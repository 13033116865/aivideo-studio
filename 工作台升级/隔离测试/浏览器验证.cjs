// 只操作本次直接创建的独立浏览器和候选服务。CDP 通过匿名管道，服务会话不输出。
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),assert=require('node:assert/strict'),{once}=require('node:events');
const base=path.dirname(__dirname),root=path.dirname(base);
const diag=process.argv[2]==='同稿诊断';
const probe=process.argv[2]==='预览';
const dest=fs.mkdtempSync(path.join(base,'验证记录',probe?'试排':'浏览器实测'));
fs.mkdirSync(path.join(__dirname,'候选草稿',path.basename(dest)));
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
async function server(){
 const s=cp.spawn(diag?'/bin/zsh':path.join(base,'启动升级工作台.command'),diag?['-f',path.join(__dirname,'原链启动.command'),'隔离验证',path.basename(dest)]:['隔离验证',path.basename(dest)],{
  cwd:base,stdio:['ignore','pipe','pipe','pipe'],env:{...(diag?{'候选验证编号':path.basename(dest)}:{TMPDIR:tmp}),HOME:tmp,LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin'}});
 srv=s;
 s.stdout.on('data',b=>log(b.toString().trim()));s.stderr.on('data',b=>log(b.toString().trim().slice(0,600)));
 const data=await Promise.race([once(s.stdio[3],'data'),once(s,'exit').then(()=>{throw Error('服务未就绪')})]);
 url=data[0].toString().trim();origin=new URL(url).origin;
 assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/)
}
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
async function stop(){
 await click('#stop');await click('#stopNow');
 for(let i=0;i<50&&srv.exitCode===null;i++)await sleep(80);
 verify(srv.exitCode===0,'点击停止后进程退出');
 let closed=false;try{await fetch(origin+'/')}catch{closed=true}
 verify(closed,'原端口不再提供页面')
}
async function run(){
 log('启动',new Date().toISOString(),path.basename(dest));
 if(diag){
   const old=path.join(__dirname,'候选草稿','浏览器实测SLELte','项目状态.json');
   assert.equal(fs.realpathSync(old),old);fs.copyFileSync(old,path.join(testing,'项目状态.json'),fs.constants.COPYFILE_EXCL);
   log('仅检查合成元数据，诊断进程无出片入口，历史稿只作输入');
 }
 if(['回放','重试'].includes(process.argv[2]))prepareReplay();
 await server();await boot();await enter();
 await snap('桌面工作台');
 await viewport(390,844);await sleep(200);await snap('窄屏工作台');
 verify(await js('document.body.scrollWidth===390'),'窄屏无横向溢出');
 await viewport(1440,940);
 if(diag){
  await clickProject('d0a36b9f0cc54bf1c');await wait('project.trial?.state==="failed"','查阅原稿');
  assert.ok(await js('db.test&&project.rev===9'));
  await click('#produce');await wait('project.trial?.state==="busy"','工作线程读取合成参数');
  await clickProject('989dc4a9');await wait('video.readyState>=1','后台原片');await click('#play');await wait('video.currentTime>0.1','播放');await click('#play');
  await clickProject('d0a36b9f0cc54bf1c');
  for(let i=0;i<700&&!fs.existsSync(path.join(testing,'读取结束'));i++)await sleep(200);
  log(fs.readFileSync(path.join(testing,'读取结果.txt'),'utf8').trim());
  verify(fs.readFileSync(path.join(testing,'读取结束'),'utf8')==='0','浏览器同开，服务线程两次非渲染合成选择');
 }else if(!probe){await exercise()}
 verify(!outside.length&&!errors.length,'页面外部请求与脚本异常均为零','本机请求 '+calls);
 await stop()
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
async function exercise(){
 if(['试制','拒绝'].includes(process.argv[2]))return production();
 if(process.argv[2]==='回放')return replay();
 if(process.argv[2]==='重试'){
  const id=replayID;
  await clickProject(id);await wait('project.trial?.state==="failed"','找回未交付候选');
  const p=await js('project.trial.request');
  verify(await js('!sample&&project.approved===4&&!document.querySelector("#produce").disabled'),'上次失败已保留当前稿，可手动重试');
  await snap('从失败状态恢复');
  const gate=async name=>{
   const proc=cp.spawn(path.join(root,'运行依赖/调度环境/bin/python'),['-IB',path.join(__dirname,name+'.py')],{
    cwd:root,env:{LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin:/usr/sbin:/sbin'},stdio:['ignore','pipe','pipe']});
   let msg='';for(const stream of [proc.stdout,proc.stderr]){stream.setEncoding('utf8');stream.on('data',b=>msg+=b)}
   const [code]=await once(proc,'close');log(msg.trim());assert.equal(code,0,name+'未通过，未点击');
  };
  await gate('最后一次前核');await gate('入口环境对照');await gate('最后一次前核');
  assert.deepEqual(p,JSON.parse(fs.readFileSync(path.join(__dirname,'候选草稿','浏览器实测E9Ej9f','导出稿277959a32f03b6f7e400208f.json'))));
  verify(await js('!down&&!db.active&&ready()===false&&project.trial.state==="failed"&&project.rev===9&&db.full.ok&&db.test&&db.allowed.includes("e0c840c6")'),'原稿、核验、连接和隔离状态在点击前一致');
  return produceAndCompare(id,p.version,p.lines[0][0],async()=>tx('trial',{id,rev:await js('project.rev'),version:p.version}));
 }
 if(process.argv[2]==='边界')return limits();
 const pip='2fd2f9ba',edu='c023e1a3',season='e0c840c6';
 verify(await js('db.full.ok&&db.allowed.length===6'),'实际正式全批核验及逐片核验通过');
 await clickProject(pip);await wait('video.readyState>=1&&active===0','画中画可加载');
 await tab(1);await input(field,'隔离前专属文本，不应出现在停用后的返回中。');await click('#save');await wait('project.versions.length===1','受限片测试稿');
 await tab(0);
 await js('window.keep=[video.src,video.poster,document.querySelector("#strip img").src];true');
 verify(await js('Promise.all(keep.map(u=>fetch(u).then(r=>r.ok&&r.headers.get("Cache-Control")==="no-store"))).then(a=>a.every(Boolean))'),'先热身视频、封面和抽帧缓存，确认禁止存储');
 await click('#play');await wait('!video.paused&&video.currentTime>0.1','已有预览播放');
 fs.writeFileSync(path.join(testing,'限制日期.txt'),'2027-01-27',{flag:'wx'});
 const blocked=await js('Promise.all(keep.map(u=>fetch(u,{headers:{Range:"bytes=0-512"}}).then(r=>r.status)))');
 verify(blocked.every(x=>x===403),'到期即拒绝已有视频、封面与缩略图直链',JSON.stringify(blocked));
 await wait('!db.films["2fd2f9ba"]&&project.film!=="2fd2f9ba"&&video.paused&&!video.src.includes("2fd2f9ba")','自动撤下当前视频');
 await click('#shield');await snap('凭证到期局部隔离');await click('#close');
 const absent=async words=>js('api("state").then(r=>'+JSON.stringify(words)+'.every(s=>!JSON.stringify(r).includes(s)))');
 verify(await absent([pip,'同一根木杆','影子为什么会变长','隔离前专属文本','讲师位置']),'到期数据未进入原片、草稿、素材或学习返回');
 verify((await tx('check',{film:pip}))===403,'拒绝停用项目预检');
 verify((await tx('trial',{id:pip,rev:1,version:1}))===403,'停用项目拒绝出样');
 verify(await js('!document.body.innerText.includes("影子为什么会变长")&&!document.querySelector("#strip").innerHTML.includes("2fd2f9ba")'),'已热加载的播放器和工作区撤下');
 verify((await tx('change',{op:'rename',id:pip,rev:1,value:'到期后禁止写入'}))===403,'拒绝停用项目修改');
 verify((await tx('change',{op:'new',name:'到期后禁止创建',film:pip}))===403,'拒绝停用项目新建');
 await clickProject(edu);await wait('video.readyState>=1&&[...document.images].every(x=>x.naturalWidth>0)','第二项目预热');
 await js('window.previous=[video.src,video.poster,document.querySelector("#strip img").src];true');
 const area=path.join(testing,'核验副本'),draft=path.join(area,'脚本.json');
 const manifest=JSON.parse(fs.readFileSync(path.join(base,'程序/只读清单.json'),'utf8'));
 fs.mkdirSync(area);
 fs.copyFileSync(path.join(root,manifest.专题.教育.脚本),draft,fs.constants.COPYFILE_EXCL);
 verify(await js('api("live").then(v=>v.allowed.includes("c023e1a3"))'),'核验副本齐全时教学项目可用');
 fs.renameSync(draft,path.join(area,'留存脚本.json'));
 verify(await js('Promise.all(previous.map(u=>fetch(u).then(r=>r.status))).then(a=>a.every(n=>n===403))'),'隔离模拟脚本缺失后，第二片缓存和直链拒绝');
 await wait('db.allowed.length===4','其余四片可用');
 verify((await tx('check',{film:edu}))===403,'拒绝缺件项目预检');
 verify((await tx('change',{op:'pin',id:edu,rev:0,value:true}))===403,'拒绝缺件项目写入');
 verify(await absent([edu,'算出日均时长','用电子表格计算平均数']),'教学资料、脚本和历史任务不会下发');
 await clickProject(season);await click('#check');await click('#run');await wait('document.querySelector("#result .good")!==null','四季仍可预检');await click('#close');
 await click('.shot[data-jump="3"]');await wait('video.currentTime>12.3&&!video.paused','其他专题可播放');
 await click('#play');await tab(1);await input(field,'隔离验证，仍可保存。');await click('#save');await wait('project.versions.length===1','保存独立项目');
 verify(await js('db.allowed.length===4&&db.full.ok&&project.film==="e0c840c6"'),'两个局部阻断保留正式启动核查证据，四季可预检、播放和改稿');
 await snap('其他项目可用');
 await clickProject('989dc4a9');await wait('video.readyState>=1&&active===0','待验证本机状态');
 await js('window.moonURL=video.src;true');
 fs.writeFileSync(path.join(testing,'月球草稿.json'),'{',{flag:'wx'});
 verify(await js('fetch(moonURL).then(r=>r.status===403)'),'草稿区损坏后旧链接不等心跳即拒绝');
 await wait('db.allowed.length===3&&project.film==="e0c840c6"','退出损坏项目');
 await stop();
 await server();await enter();
 verify(await js('db.blocked.length===3&&db.allowed.length===3&&db.full.ok&&db.projects.e0c840c6.versions.length===1'),'重启时过期、缺件、另一专题状态损坏仅阻断对应专题');
 await click('#shield');await snap('重启局部隔离');await click('#close');
 verify(fs.readFileSync(path.join(testing,'月球草稿.json'),'utf8')==='{','无覆盖损坏状态');
}

async function production(){
 const first='北半球入夏，南半球却入冬了。';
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
 if(process.argv[2]==='拒绝'){
 await save('北半球是夏天，南半球却是冬天。A',2);
 await approve(3);
 await click('#produce');await wait('project.trial?.state==="failed"','后端实际拒绝非规范改稿',16000);
 const reason=await js('project.trial.message');
 verify(reason.includes('中文')&&await js('!sample&&video.src.includes("/v/e0c840c6")'),'真实失败原因可见，保留原片',reason);
 await snap('输入被后端拒绝');
 }
 const version=process.argv[2]==='拒绝'?3:2;
 await save(first,version);
 verify(await js('project.approved===1'),'另存改稿使脚本及下游失效');
 await approve(4);
 await tab(1);
 verify(await submit({rev:2})===409,'拒绝过时修订');
 verify(await submit({version:version-1})===409,'拒绝旧版本');
 await snap('真实改稿出样前');
 if(process.argv[2]==='拒绝')return;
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
 await reopen(id);
}
async function reopen(id){
 await stop();await server();await enter();await clickProject(id);
 verify(await js('ready()&&project.approved===3&&project.trial.state==="ready"'),'服务重启后保留对应版本，新片依然待审');
 await click('#sample');await wait('sample&&video.currentTime>0.1&&!video.paused','重启后新片播放');await click('#play');
 await tab(3);await snap('新片复核与技术证据');
 await viewport(390,844);await js('window.scrollTo(0,0)');await sleep(300);
 verify(await js('document.documentElement.scrollWidth===390'),'审片版窄屏无横向溢出');await snap('窄屏审片切换');
 await viewport(1440,940);
}
async function compare(id){
 if(!await js('sample&&!video.paused'))await click('#sample');
 await wait('sample&&!video.paused&&video.currentTime>0.5&&video.videoWidth===1920&&[...document.images].every(i=>i.naturalWidth>0)','审片实际播放和缩略图',18000);
 await click('#play');
 const info=await js('({task:project.trial.receipt.任务,src:video.src.endsWith(project.trial.receipt.任务.slice(2)),time:video.currentTime,duration:video.duration,frames:film.frames,caption:film.shots[0].caption,shot2:film.shots[1].frame})');
 verify(info.src&&Math.abs(info.frames/24-info.duration)<.045&&info.caption==='北半球入夏，南半球却入冬了。','新片实际播放，文本及时长核实',JSON.stringify(info));
 await snap('新审片版播放');
 await click('.shot[data-jump="1"]');await wait('active===1&&video.currentTime>film.shots[1].frame/24+.06','新版第二镜');await click('#play');
 verify(await js('active===1&&video.currentTime<film.shots[1].frame/24+1'),'按新版时码跳播');
 await click('#original');await click('#play');await wait('!sample&&video.currentTime>0.4&&!video.paused&&video.videoWidth===1920','原片比较');await click('#play');
 verify(await js('video.src.includes("/v/e0c840c6")&&film.frames===1064&&film.shots[0].caption==="北半球过夏天时，南半球却在过冬。"'),'回看原片，原文和原时码未改');
 await snap('回看四季原片');
 await click('#sample');await wait('sample&&video.currentTime>0.2&&!video.paused','重新跳回试制片');await click('#play');
 await tab(3);verify(await js('document.querySelector("#contents").innerText.includes("待本人视听")&&project.approved===3'),'新片单独展示技术检查和人工待审');
}


// 回放只读已成功的隔离产物。改动限新建的本次候选状态，不触发新试制。
let replayID;
function prepareReplay(){
 const prior=process.argv[3];
 assert.match(prior,/^浏览器实测[A-Za-z0-9_-]{6}$/);
 const src=path.join(__dirname,'候选草稿',prior,'项目状态.json');
 assert.equal(fs.realpathSync(src),src);
 const retry=process.argv[2]==='重试';
 const p=Object.values(JSON.parse(fs.readFileSync(src,'utf8')).items).find(p=>p.trial?.state===(retry?'failed':'ready'));
 assert.ok(p&&p.approved===(retry?4:3)&&p.film==='e0c840c6');
 if(retry){
  assert.equal(prior,'浏览器实测E9Ej9f');assert.equal(p.id,'d0a36b9f0cc54bf1c');assert.equal(p.rev,9);
  assert.ok(!fs.existsSync(path.join(root,'改稿试制/试制任务/任务a1fe8856b113a4dcfcd5648a1ac6410e')));
 }
 replayID=p.id;
 fs.copyFileSync(src,path.join(testing,'项目状态.json'),fs.constants.COPYFILE_EXCL);
 log(retry?'候选故障恢复来源':'只读回放来源',prior,replayID);
}
async function replay(){
 const id=replayID;
 await clickProject(id);await compare(id);
 await reopen(id);
 await tab(4);await click('[data-version="0"]');
 verify(await js('document.querySelector("#form").innerText.includes("北半球过夏天时，南半球却在过冬。")'),'审片版下查询原始版本仍为原文');
 await click('#close');
 await js('window.oldTrial=[video.src,document.querySelector("#strip img").src];true');
 const before=await js('project.rev');
 verify(await tx('change',{op:'accept',id,rev:before,value:{step:3,note:'没有绑定审片任务'}})===400,'拒绝沿用无任务号的成片审批');
 await click('#original');await click('[data-step="3"]');await input('#note','本机联调验证，不是人工审片。');
 verify(await js('document.querySelector("#accept").disabled'),'原片对照视图不能替新片确认');
 await click('#sample');await wait('!video.paused&&video.currentTime>0.08');await click('#play');await click('#accept');
 await wait('project.approved===4','本机新片复核');
 verify(await js('project.events.at(-1).detail.includes(project.trial.receipt.任务)'),'新片本机复核明确绑定任务号');
 await tab(1);await input(field,'北半球过夏天时，南半球却在过冬。');await click('#save');
 await wait('project.versions.length===3&&project.approved===1&&!sample&&!project.trial','新稿下游失效');
 verify(await js('Promise.all(oldTrial.map(u=>fetch(u).then(r=>r.status))).then(a=>a.every(n=>n===403))'),'另存后旧审片版视频及缩略图直链均拒绝');
 await snap('改稿后撤销下游');
}
async function limits(){
 await clickProject('e0c840c6');
 const id='e0c840c6';
 const change=async(op,value)=>tx('change',{id,op,value,rev:await js('project.rev')});
 verify(await change('accept',{step:2,note:'不可跨级'})===400,'拒绝跳级复核');
 verify(await change('save',[['','空白']])===400,'拒绝镜数不符');
 await tab(1);const long='本机测试'.repeat(11);
 await input(field,long);
 await send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 await wait('down','页面断线');await snap('断线保留编辑');
 await send('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 await wait('!down','页面恢复');
 verify(await js(Q(field)+'.value')===long,'断开后自动恢复并保留编辑');
 await click('#save');await wait('project.versions.length===1','保存测试文案');
 for(let k=0;k<3;k++){
  await click('[data-step="'+k+'"]');await input('#note','隔离测试复核，不是人工评分');await click('#accept');
  await wait('project.approved==='+(k+1),'复核');
 }
 await click('#produce');
 await wait('document.querySelector("#notice").textContent.includes("过长")','超长警示');
 verify(await js('!db.active&&!project.trial&&project.approved===3'),'超长文案在导出前拒绝');
 await snap('超长输入阻断');
 const sent=await js('({id:project.id,rev:project.rev,version:project.versions.length})');
 verify(await tx('trial',{...sent,approved:4,lines:[]})===400,'拒绝浏览器附加审批或正文');
 await click('[data-step="0"]');await input('#note','重新检查第一步意见');await click('#comment');
 await wait('project.approved===0','修改研究意见');
 verify(await js('project.events.at(-1).invalid.length===3'),'修改首步意见撤销全部后续复核');
 verify(!fs.readdirSync(testing).some(k=>k.startsWith('导出稿')),'未生成导出稿');
}
