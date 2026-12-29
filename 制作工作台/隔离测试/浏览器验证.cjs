// 只操作本次直接创建的独立浏览器和候选服务。CDP 通过匿名管道，服务会话不输出。
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),assert=require('node:assert/strict'),{once}=require('node:events');
const base=path.dirname(__dirname),root=path.dirname(base);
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
 while(Date.now()-t<ms){if(await js(expr))return;await sleep(80)}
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
 const s=cp.spawn(path.join(base,'启动工作台.command'),['隔离验证',path.basename(dest)],{
  cwd:base,stdio:['ignore','pipe','pipe','pipe'],env:{HOME:tmp,TMPDIR:tmp,LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin'}});
 srv=s;
 s.stdout.on('data',b=>log(b.toString().trim()));s.stderr.on('data',b=>log(b.toString().trim().slice(0,600)));
 const data=await Promise.race([once(s.stdio[3],'data'),once(s,'exit').then(()=>{throw Error('服务未就绪')})]);
 url=data[0].toString().trim();origin=new URL(url).origin;
 assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/)
}
async function boot(){
 const bin='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
 chrome=cp.spawn(bin,['--headless=new','--remote-debugging-pipe','--user-data-dir='+path.join(tmp,'配置'),'--disk-cache-dir='+path.join(tmp,'缓存'),'--no-first-run','--no-default-browser-check','--no-proxy-server','--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--disable-breakpad','--disable-default-apps','--disable-domain-reliability','--disable-client-side-phishing-detection','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--mute-audio','about:blank'],{
  cwd:__dirname,env:{HOME:tmp,TMPDIR:tmp,LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin'},stdio:['ignore','ignore','pipe','pipe','pipe']});
 chrome.stderr.on('data',()=>{});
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
 await server();await boot();await enter();
 await snap('桌面工作台');
 await viewport(390,844);await sleep(200);await snap('窄屏工作台');
 verify(await js('document.body.scrollWidth===390'),'窄屏无横向溢出');
 await viewport(1440,940);
 if(!probe){await boundaries();await exercise()}
 verify(!outside.length&&!errors.length,'页面外部请求与脚本异常均为零','本机请求 '+calls);
 await stop()
}
run().catch(async ex=>{
 log('失败',String(ex.message).split('\n')[0],errors.length?'页面脚本异常 '+errors.length:'');
 if(sessionId)try{await snap('中断现场');log('页面状态',await js('document.body.innerText.slice(0,210)'))}catch{}
 process.exitCode=1
}).finally(async()=>{
 if(chrome?.exitCode===null){
  try{await send('Browser.close')}catch{}
  for(let i=0;i<30&&chrome.exitCode===null;i++)await sleep(100);
  if(chrome.exitCode===null)chrome.kill('SIGTERM')
 }
 if(srv?.exitCode===null){srv.kill('SIGTERM');await once(srv,'exit')}
 if(chrome?.exitCode!==null&&path.dirname(tmp)===__dirname)fs.rmSync(tmp,{recursive:true,force:true,maxRetries:3});
 log('收尾',new Date().toISOString())
});

async function exercise(){
 await click('#qaLink');verify(await js('document.querySelector("#contents").innerText.includes("七维人工评价")'),'质检快捷入口');
 await click('[data-tab="0"]');
 const name='候选 · 四季审片',line='候选口播，核对北半球的季节。';
 const fsel=s=>'[data-id="'+s+'"]';
 const t=i=>'[data-tab="'+i+'"]';
 const changeField='[data-i="0"][data-j="0"]';
 const ids=['989dc4a9','e0c840c6','6146fa69','c023e1a3','2fd2f9ba','6280d2ed'];
 let sum=0;
 await viewport(390,844);await click('#drawer');await click(fsel(ids[1]));
 verify(await js('document.querySelector("h1").textContent==="为什么会有四季"'),'窄屏切换原片');
 await click('#strip [data-jump="2"]');
 await wait('document.querySelector("video").currentTime>8.32&&!document.querySelector("video").paused','窄屏跳播');
 await click('#play');await snap('窄屏跳转');
 await viewport(1440,940);
 for(const id of ids){
  await click(fsel(id));
  await wait('document.querySelector("video").readyState>=1&&[...document.images].every(el=>el.naturalWidth>0)','读取抽帧');
  verify(await js('[...document.querySelectorAll("#strip time")].every((el,i)=>el.textContent===document.querySelectorAll(".shot time")[i].textContent)'),'逐镜时码一致 '+id);
  const data=await js('({name:film.name,id:film.id,shots:film.shots.length,sec:video.duration,expected:film.frames/24})');
  verify(id===data.id&&Math.abs(data.sec-data.expected)<.046,'媒体时长与帧数对应',JSON.stringify(data));sum+=data.shots;
  await click('.shot[data-jump="3"]');
  await wait('video.currentTime>film.shots[3].frame/24+.08&&!video.paused&&active===3&&video.videoWidth===1920','第4镜跳转');
  await click('#play');
  const delta=await js('video.currentTime-film.shots[3].frame/24');
  verify(delta>=0&&delta<2,'原片跳至第4镜并实际播放',id+' 实播偏移 '+delta.toFixed(3)+' 秒');
  if(id===ids[4])await snap('画中画跳转');
  await click('#check');await click('#run');await wait('document.querySelector("#result .box")','只读预检',30000);
  const ok=await js('document.querySelector("#result .good")?.textContent');
  verify(ok?.includes('退出码 0'),'预检 '+id,ok);
  log('实际返回',await js('document.querySelector("#result").textContent'));
  if(id===ids[5])await snap('企业预检');
  await click('#close');
  await click(t(2));verify(await js('document.querySelectorAll(".source").length>0&&!document.querySelector("#contents a")'),'研究和素材仅纯文本 '+id);
  if(id===ids[1])await snap('四季资料');
  await click(t(3));verify(await js('document.querySelector("#contents").innerText.split("待审").length-1===7'),'七维待审 '+id);
  await click(t(4));verify(await js('document.querySelector("#contents").innerText.includes("复验已封存")'),'候选复验封存显示 '+id)
 }
 verify(sum===50,'六片五十镜全部缩略图可解码');
 await click('#new');await pick('#type','科学科普');await pick('#topic',ids[1]);await input('#newName',name);
 await click('#create');await wait('project.name==="候选 · 四季审片"','新建独立方案');
 const id=await js('project.id');
 verify(await js('project.film==="e0c840c6"&&project.approved===0&&project.versions.length===0'),'选择类型与主题并建方案');
 await click('#manage');await input('#rename','候选 · 四季审片方案');await click('#applyName');await wait('project.name==="候选 · 四季审片方案"','重命名');
 verify(await js('film.name==="为什么会有四季"'),'改项目名后原片仍一致');
 await click('#manage');await click('#pin');await wait('project.pinned','置顶');
 await input('#search','候选');verify(await js('document.querySelectorAll("#projects button").length===1'),'项目搜索');
 await input('#search','四季');
 await click(t(1));await input(changeField,'   ');await click('#save');
 verify(await js('document.querySelector("#notice").textContent.includes("填写")&&project.versions.length===0'),'空输入阻断写入');
 await input(changeField,line);await click('#save');await wait('project.versions.length===1','另存脚本');
 await sleep(200);await snap('脚本另存');
 await viewport(390,844);await js('document.querySelector("#panel").scrollIntoView()');await sleep(200);await snap('窄屏编辑');
 verify(await js('document.body.scrollWidth===390'),'窄屏脚本区无横向溢出');
 await js('window.scrollTo(0,0)');await viewport(1440,940);
 await click('[data-step="2"]');await input('#note','候选顺序校验');
 verify(await js('document.querySelector("#accept").disabled'),'未通过前置步骤，界面锁定');
 await click('#comment');await wait('project.notes[2]==="候选顺序校验"','保存意见');
 const status=async body=>js('fetch("/api/change",{method:"POST",headers:{"X-Studio":ticket,"Content-Type":"application/json"},body:JSON.stringify('+JSON.stringify(body)+')}).then(r=>r.status)');
 let rev=await js('project.rev');
 const req={op:'accept',id,rev,value:{step:2,note:'仅隔离验证'}};
 verify(await status(req)===400,'后端拒绝越序复核');
 verify(await status({...req,rev:rev-1})===409,'旧版本写入冲突保护');
 verify(await status({...req,op:'save',value:[]})===400,'后端拒绝镜数异常');
 verify(await status({...req,op:'rename',value:'超'.repeat(37)})===400,'后端拒绝超长项目名');
 verify(await status({...req,op:'rename',value:'甲\0乙'})===400,'后端拒绝控制字符');
 await click('[data-review="0"]');
 for(let i=0;i<4;i++){
  await input('#note','候选流程验证 · 第'+(i+1)+'步，仅验证本机记录');
  await click('#accept');await wait('project.approved==='+String(i+1),'顺序通过第'+(i+1)+'步')
 }
 verify(await js('project.approved===4&&document.querySelector("#accept").disabled'),'四步本机复核完成且无正式评分');
 await snap('本机复核');
 await click(t(1));await input(changeField,'第二次修改。<示例> & "原文"');await click('#save');await wait('project.versions.length===2','保存第二稿');
 verify(await js('project.approved===1&&project.events.at(-1).invalid.length===3'),'脚本改动撤销后三步，保留研究');
 await snap('审批失效');
 await click('[data-step="0"]');await input('#note','修订研究意见，仅为隔离验证');await click('#comment');await wait('project.approved===0','研究意见改动');
 verify(await js('project.events.at(-1).invalid[0]==="研究"'),'研究意见上游失效');
 await click(t(4));await click('[data-version="1"]');await click('#restore');
 verify(await js('edits[0][0]==="候选口播，核对北半球的季节。"&&dirty()'),'载入旧稿到编辑区');
 await click(fsel(ids[1]));await click('#cancel');verify(await js('dirty()'),'切换项目前保护未保存稿');
 await send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 await click('#save');await wait('!document.querySelector("#connection").hidden','真实断网提示');
 verify(await js('project.versions.length===2&&dirty()'),'断线未误报成功、保留输入');await snap('连接中断');
 await send('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 await wait('document.querySelector("#connection").hidden','自动恢复心跳',10000);
 await click('#save');await wait('project.versions.length===3','重连重试');
 verify(await js('project.versions[0].lines[0][0]===project.versions[2].lines[0][0]'),'恢复后另存第三稿');
 await send('Page.reload',{ignoreCache:true});await sleep(450);
 await wait('document.querySelector('+JSON.stringify(fsel(id))+')!==null','刷新读取项目');
 verify(await js('project.id==='+JSON.stringify(id)),'刷新返回同一本机方案');await click(t(4));
 verify(await js('project.versions.length===3&&project.approved===0&&db.projects.e0c840c6.versions.length===0'),'刷新恢复记录，原项目未改');
 await snap('版本记录');
 await stop();
 await server();await enter();await click(fsel(id));await click(t(1));
 verify(await js('project.versions.length===3&&project.notes[0].includes("修订研究")&&project.pinned'),'服务重启后读取脚本、意见与置顶状态');
 await viewport(390,844);await click(t(3));await js('document.querySelector("#panel").scrollIntoView()');await sleep(200);
 verify(await js('document.documentElement.scrollWidth===390'),'窄屏复核页无溢出');await snap('窄屏复核');
 await js('window.scrollTo(0,0)');await viewport(1440,940);
}

async function boundaries(){
 // 固定本机候选端口，验证本工程的请求契约。不重用其他页面或服务。
 const http=require('node:http');
 const token=new URL(url).hash.slice(1);
 function invoke(pathname,headers={},body=null){
  return new Promise((resolve,reject)=>{
   const req=http.request({hostname:'127.0.0.1',port:new URL(origin).port,method:body?'POST':'GET',path:pathname,
    headers:{Origin:origin,Referer:origin+'/','Sec-Fetch-Site':'same-origin','X-Studio':token,'Content-Type':'application/json',...headers}},
    res=>{let n=0;res.on('data',c=>n+=c.length);res.on('end',()=>resolve([res.statusCode,n]))});
   req.on('error',reject);req.end(body)
  })
 }
 const f='/api/live';
 for(const [h,label] of [[{Host:'localhost'},'Host 不符'],[{Origin:'null'},'来源不符'],[{'Sec-Fetch-Site':'cross-site'},'非同源'],[{'X-Studio':''},'缺少会话']])
  verify((await invoke(f,h))[0]===403,'拒绝'+label);
 verify((await invoke('/api/check',{},'{"film":"未登记"}'))[0]===400,'只允许六个登记编号');
 verify((await invoke('/api/check',{},'{"film":"989dc4a9","extra":1}'))[0]===400,'不接受附加预检参数');
 verify((await invoke('/api/change',{},'{"op":"new","op":"rename"}'))[0]===400,'拒绝重复字段');
 verify((await invoke('/api/change',{},' '.repeat(48001)))[0]===413,'拒绝超过写入上限的请求');
 verify((await invoke('/unknown'))[0]===404,'未登记资源不提供访问');
 const v='/m/'+token+'/v/989dc4a9';
 const r=await invoke(v,{range:'bytes=0-1023'});
 verify(r[0]===206&&r[1]===1024,'媒体按段读取 1024 字节');
 verify((await invoke(v,{range:'bytes=9999999999-'}))[0]===416,'拒绝越界媒体区间');
 verify(!fs.existsSync(path.join(__dirname,'候选草稿',path.basename(dest),'项目状态.json')),'只读操作与无效请求不创建状态');
}
