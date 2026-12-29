// 只操作本次直接创建的独立浏览器和候选服务。CDP 通过匿名管道，服务会话不输出。
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),assert=require('node:assert/strict'),{once}=require('node:events');
const base=path.dirname(__dirname),root=path.dirname(base);
const key=process.argv[2];
assert.match(key,/^浏览器实测[A-Za-z0-9_-]{6}$/);
const dest=path.join(base,'验证记录',key);
assert.equal(fs.realpathSync(dest),dest);
const tmp=fs.mkdtempSync(path.join(__dirname,'临时浏览器'));
const log=(...s)=>{console.log(...s);fs.appendFileSync(path.join(dest,'运行日志.txt'),s.join(' ')+'\n')};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let srv,chrome,url,sessionId,origin,seq=0,buffer='',errors=[],outside=[],calls=0;
const pending=new Map();
function send(method,params={},sid=sessionId){
 return new Promise((resolve,reject)=>{
  const id=++seq;
  const timer=setTimeout(()=>{pending.delete(id);reject(Error('响应超时 '+method))},40000);
  pending.set(id,m=>{clearTimeout(timer);if(m.error)reject(Error(method+' '+m.error.message));else resolve(m.result)});
  chrome.stdio[3].write(JSON.stringify({id,method,params,sessionId:sid})+'\0')
 })
}
const js=async expression=>{
 const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,userGesture:true});
 if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description?.split('\n')[0]||r.exceptionDetails.text);
 return r.result.value
};
async function wait(expr,label='条件',ms=8000){
 const t=Date.now();
 while(Date.now()-t<ms){if(await js(expr))return;await sleep(ms>900000?1200:80)}
 throw Error('等待失败 '+label)
}
function verify(x,name,more=''){
 assert.ok(x,name);log('通过',name,more)
}
const viewport=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
async function snap(name){
 await js('document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))))');
 const {data}=await send('Page.captureScreenshot',{format:'png',fromSurface:true});
 fs.writeFileSync(path.join(dest,name+'.png'),Buffer.from(data,'base64'),{flag:'wx'});
 log('截图',name)
}
const Q=s=>'document.querySelector('+JSON.stringify(s)+')';
async function click(sel){
 const point=await js('(()=>{const e='+Q(sel)+';if(!e||e.disabled)return null;e.scrollIntoView({block:"nearest",inline:"nearest"});const b=e.getBoundingClientRect();const x=b.left+b.width/2,y=b.top+b.height/2;return e.contains(document.elementFromPoint(x,y))?{x,y}:null})()');
 if(!point)throw Error('不可点击 '+sel);
 for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{type,...point,button:'left',clickCount:1});
 await sleep(70)
}
async function input(sel,s){
 await click(sel);
 await js(Q(sel)+'.select()');
 await send('Input.insertText',{text:s});
 await sleep(60)
}
const pick=async(sel,value)=>js('(()=>{const e='+Q(sel)+';e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event("change",{bubbles:true}))})()');
async function boot(){
 const bin='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
 // Chrome 在 macOS 使用自身的多进程沙箱，另叠一层会引起子进程启动失败。
 // 仅把本机工作台直连。外部地址由解析规则及不可用的回环代理双重阻断。
 chrome=cp.spawn(bin,['--headless=new','--disable-crashpad-for-testing','--disable-gpu','--remote-debugging-pipe','--user-data-dir='+path.join(tmp,'配置'),'--disk-cache-dir='+path.join(tmp,'缓存'),'--no-first-run','--no-default-browser-check','--proxy-server=http://127.0.0.1:0','--proxy-bypass-list=127.0.0.1','--disable-quic','--disable-breakpad','--disable-crash-reporter','--crash-dumps-dir='+path.join(tmp,'异常'),'--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--disable-default-apps','--disable-domain-reliability','--disable-client-side-phishing-detection','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--mute-audio','about:blank'],{
  cwd:tmp,env:{HOME:tmp,TMPDIR:tmp,MAC_CHROMIUM_TMPDIR:'.',CFFIXED_USER_HOME:tmp,XDG_CACHE_HOME:tmp,XDG_CONFIG_HOME:tmp,LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin'},stdio:['ignore','ignore','pipe','pipe','pipe']});
 chrome.stderr.on('data',b=>{for(const l of b.toString().split('\n'))if(/FATAL|icu_util|sandbox initialization failed/.test(l)&&!l.includes('http'))log('浏览器诊断',l.replaceAll(tmp,'[专用缓存]').slice(0,140))});
 chrome.on('exit',(code,sig)=>{log('隔离浏览器退出',String(code),sig||'');for(const resolve of pending.values())resolve({error:{message:'浏览器退出'}});pending.clear()});
 chrome.stdio[4].setEncoding('utf8');
 chrome.stdio[4].on('data',b=>{
  buffer+=b;let i;
  while((i=buffer.indexOf('\0'))>=0){
   const m=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);
   if(m.id){pending.get(m.id)?.(m);pending.delete(m.id)}
   if(m.method==='Network.requestWillBeSent'){
    const u=m.params.request.url;if(u.startsWith('http')){calls++;if(!u.startsWith(origin+'/'))outside.push('非本机页面请求')}
   }
   if(m.method==='Network.responseReceived'&&m.params.response.status>=400)log('浏览器收到非成功状态',m.params.type,m.params.response.status);
   if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description?.split('\n')[0]||'脚本错误');
  }
 });
 log('浏览器', (await send('Browser.getVersion')).product);
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});
 sessionId=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 for(const domain of ['Page','Network','Runtime'])await send(domain+'.enable');
}
async function enter(){
 await viewport(1440,940);const page=await send('Page.navigate',{url,transitionType:'typed'});assert.ok(!page.errorText,'导航未通过');await sleep(550);
 await wait('document.querySelector("#shell")&&!document.querySelector("#shell").hidden','进入工作台');
 await wait('document.querySelector("video").readyState>=1&&[...document.images].every(x=>x.naturalWidth>0)','媒体元数据与抽帧',15000);
 await sleep(400)
}
async function run(){
 log('独立浏览器验证',new Date().toISOString(),key);
 url=fs.readFileSync(0,'utf8').trim();
 origin=new URL(url).origin;
 assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/);
 await boot();await enter();
 await viewport(1440,940);
 assert.ok(await js('db.test&&db.allowed.length===6&&!db.active'));
 await production();
 verify(!outside.length&&!errors.length,'页面外部请求与脚本异常均为零','本机请求 '+calls);
 await click('#stop');await click('#stopNow');
 await wait('stopped','确认停止');
}
Promise.resolve().then(run).catch(async ex=>{
 log('失败',String(ex.message).split('\n')[0],errors.length?'页面脚本异常 '+errors.length:'');
 if(sessionId&&chrome?.exitCode===null&&chrome.signalCode===null&&!ex.message.includes('响应超时'))try{await snap('中断现场');log('页面状态',await js('document.body.innerText.slice(0,210)'))}catch{}
 process.exitCode=1
}).finally(async()=>{
 if(chrome?.exitCode===null&&chrome.signalCode===null){
  try{await send('Browser.close')}catch{}
  for(let i=0;i<30&&chrome.exitCode===null;i++)await sleep(100);
  if(chrome.exitCode===null&&chrome.signalCode===null){
   chrome.kill('SIGTERM');
   await Promise.race([once(chrome,'exit'),sleep(3500)])
  }
 }
 if(srv?.exitCode===null){srv.kill('SIGTERM');await once(srv,'exit')}
 if((chrome?.exitCode!==null||chrome.signalCode!==null)&&path.dirname(tmp)===__dirname)fs.rmSync(tmp,{recursive:true,force:true,maxRetries:3});
 log('收尾',new Date().toISOString())
});


const testing=path.join(__dirname,'候选草稿',path.basename(dest));
const clickProject=id=>click('[data-id="'+id+'"]');
const field='[data-i="0"][data-j="0"]';
const tab=i=>click('[data-tab="'+i+'"]');
const tx=(op,body)=>js('fetch("/api/'+op+'",{method:"POST",headers:{"X-Studio":ticket,"Content-Type":"application/json"},body:JSON.stringify('+JSON.stringify(body)+')}).then(r=>r.status)');
async function production(){
 const first='北半球迎来夏天，南半球正是冬天。';
 await clickProject('e0c840c6');
 await click('#new');await input('#newName','四季 · 改稿审片');await click('#create');
 await wait('project.id.startsWith("d")&&project.film==="e0c840c6"','四季候选');
 const id=await js('project.id');
 log('本轮候选',id);
 const submit=async(opts={})=>tx('trial',{id,rev:await js('project.rev'),version:await js('project.versions.length'),...opts});
 verify((await submit({id:'989dc4a9',rev:0,version:0}))===400,'非四季拒绝出样');
 verify((await submit())===400,'未改稿拒绝出样');
 verify((await submit({path:'任意路径'}))===400,'不接受浏览器指定路径');
 const save=async(s,v)=>{
  await tab(1);await input(field,s);await input('[data-i="0"][data-j="1"]',s);
  await click('#save');await wait('project.versions.length==='+v,'另存 V'+v)
 };
 const approve=async(end)=>{
  const start=await js('project.approved');
  for(let i=start;i<end;i++){
   await click('[data-step="'+i+'"]');await input('#note','隔离联调 · 当前版本第'+(i+1)+'步本机复核，未作正式人评');await click('#accept');
   await wait('project.approved==='+(i+1),'本机复核 '+(i+1))
  }
 };
 await save('北半球过夏天时，南半球却在过冬！',1);
 await approve(2);
 verify(await js('document.querySelector("#produce").disabled')&&await submit()===400,'仅前两步拒绝');
 await approve(3);
 verify(await submit()===400,'只有标点变化，不构成改稿');
 const version=2;
 await save(first,version);
 verify(await js('project.approved===1'),'另存改稿使脚本及下游失效');
 await approve(4);
 await tab(1);
 verify(await submit({rev:2})===409,'拒绝过时修订');
 verify(await submit({version:version-1})===409,'拒绝旧版本');
 await snap('真实改稿出样前');
 const jobs=fs.readdirSync(path.join(root,'改稿试制/运行记录')).filter(n=>n.startsWith('任务'));
 assert.equal(jobs.length,2,'出现其他新任务，本次不出片');
 await produceAndCompare(id,version,first,submit)
}
async function produceAndCompare(id,version,first,submit){
 await js('document.querySelector("#produce").addEventListener("click",e=>window.trustedClick=e.isTrusted,{once:true});true');
 await click('#produce');verify(await js('window.trustedClick===true'),'Chrome 真实鼠标事件');await wait('project.trial?.state==="busy"','单路任务启动');
 verify(await submit()===400,'并发重复提交被拦截');
 verify(await tx('change',{id,rev:await js('project.rev'),op:'pin',value:true})===400,'渲染期间拒绝修改该方案');
 await snap('锁定当前版本');
 const expected=await js('project.trial.request');
 verify(expected.approved===4&&expected.version===version&&expected.lines.length===10&&expected.lines[0][0]===first,'实际导出十镜与已完成步骤相同');
 const copy=JSON.parse(fs.readFileSync(path.join(testing,await js('project.trial.export')),'utf8'));assert.deepEqual(expected,copy);
 log('导出文件',await js('project.trial.export'),'修订',expected.rev);
 await clickProject('989dc4a9');await wait('video.readyState>=1','后台制作期间访问月球');await click('#play');await wait('video.currentTime>0.08','后台播放');await click('#play');
 verify(await js('project.film==="989dc4a9"&&!document.querySelector("#sampleBar:not([hidden])")'),'出样不阻断其他项目');
 await clickProject(id);
 await wait('project.trial?.state!=="busy"','后台任务回传',905000);
 const job=await js('project.trial');
 if(job.state!=='ready')throw Error('未交付 '+job.message);
 log('新片回执',JSON.stringify(job.receipt),'总帧',job.frames,'检查数',Object.keys(job.checks).length,'本机耗时秒',job.seconds);
 verify(await js('project.approved===3&&project.notes[3]===""&&project.events.at(-1).invalid.includes("成片对照")'),'旧成片复核 4/4 失效为 3/4，清空旧意见');
 await compare(id);
 verify(await submit()===400,'完成后同版本请求不重做');
 await tab(3);await snap('新片复核与技术证据');
 await viewport(390,844);await js('window.scrollTo(0,0)');await sleep(300);
 verify(await js('document.documentElement.scrollWidth===390'),'窄屏无横向溢出');await snap('窄屏审片切换');
 await viewport(1440,940);
}
async function compare(id){
 if(!await js('sample&&!video.paused'))await click('#sample');
 await wait('sample&&!video.paused&&video.currentTime>0.5&&video.videoWidth===1920&&[...document.images].every(i=>i.naturalWidth>0)','审片实际播放和缩略图',18000);
 await click('#play');
 const info=await js('({task:project.trial.receipt.任务,src:video.src.endsWith(project.trial.receipt.任务.slice(2)),time:video.currentTime,duration:video.duration,frames:film.frames,caption:film.shots[0].caption,shot2:film.shots[1].frame})');
 verify(info.src&&Math.abs(info.frames/24-info.duration)<.045&&info.caption==='北半球迎来夏天，南半球正是冬天。','新片实际播放，文本及时长核实',JSON.stringify(info));
 await snap('新审片版播放');
 await click('.shot[data-jump="1"]');await wait('active===1&&video.currentTime>film.shots[1].frame/24+.06','新版第二镜');await click('#play');
 verify(await js('active===1&&video.currentTime<film.shots[1].frame/24+1'),'按新版时码跳播');
 await click('#original');await click('#play');await wait('!sample&&video.currentTime>0.4&&!video.paused&&video.videoWidth===1920','原片比较');await click('#play');
 verify(await js('video.src.includes("/v/e0c840c6")&&film.frames===1064&&film.shots[0].caption==="北半球过夏天时，南半球却在过冬。"'),'回看原片，原文和原时码未改');
 await snap('回看四季原片');
 await click('#sample');await wait('sample&&video.currentTime>0.2&&!video.paused','重新跳回试制片');await click('#play');
 await tab(3);verify(await js('document.querySelector("#contents").innerText.includes("待本人视听")&&project.approved===3'),'新片单独展示技术检查和人工待审');
}


