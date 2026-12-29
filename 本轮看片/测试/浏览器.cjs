// 只用本机新建的临时 Chrome 配置与匿名管道。逐个打开本地页，禁止外网与下载。
'use strict';
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),assert=require('node:assert/strict');
const {pathToFileURL,fileURLToPath}=require('node:url'),{createHash}=require('node:crypto'),{once}=require('node:events');
const root=path.resolve(__dirname,'..'),index=path.join(root,'本轮看片.html');
const preview=process.argv[2]==='试排',control=process.argv[2]==='--原片对照';
const season=process.argv[2]==='--四季通播';
const full=process.argv[2]==='--通播'||season;
assert.ok(process.argv.length===2||((preview||full||control)&&process.argv.length===3));
const dest=fs.mkdtempSync(path.join(root,'记录',preview?'试排':control?'原片对照':season?'四季通播':full?'全程播放':'浏览器实测'));
const tmp=fs.mkdtempSync(path.join(root,'缓存/临时','独立看片'));
const log=(...a)=>{console.log(...a);fs.appendFileSync(path.join(dest,'运行日志.txt'),a.join(' ')+'\n')};
const waitMs=ms=>new Promise(r=>setTimeout(r,ms));
const hash=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const record={启动:new Date().toISOString(),入口摘要:hash(index),脚本摘要:hash(__filename),试排:preview,操作:[],关联:[],截图:{},异常:[],非本地请求:0};
const entry=pathToFileURL(index).href;
let chrome,sid,mainId,buffer='',count=0,tail='',exited=false;
const pending=new Map();
function send(method,params={},sessionId=sid){
 return new Promise((resolve,reject)=>{
  if(exited)return reject(Error('浏览器已退出 '+tail.slice(-400)));
  const id=++count;
  const timer=setTimeout(()=>{pending.delete(id);reject(Error('响应超时 '+method))},12000);
  pending.set(id,m=>{clearTimeout(timer);if(m.error)reject(Error(method+' '+m.error.message));else resolve(m.result)});
  chrome.stdio[3].write(JSON.stringify({id,method,params,sessionId:sessionId??undefined})+'\0')
 })
}
async function js(expression,target=sid){
 const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},target);
 if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description?.split('\n')[0]||r.exceptionDetails.text);
 return r.result.value
}
async function until(expr,label,target=sid){
 for(let n=0;n<125;n++){if(await js(expr,target))return;await waitMs(65)}
 throw Error('等待失败 '+label)
}
const viewport=async(width,height)=>{
 await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
 await waitMs(160);
 assert.ok(await js('innerWidth==='+width+'&&document.documentElement.scrollWidth<=innerWidth'),'横向溢出 '+width)
};
async function snap(name){
 await js('document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))))');
 const {data}=await send('Page.captureScreenshot',{format:'png',fromSurface:true});
 const p=path.join(dest,name+'.png');
 fs.writeFileSync(p,Buffer.from(data,'base64'),{flag:'wx'});record.截图[path.basename(p)]=hash(p);
 log('截图',name)
}
const Q=s=>'document.querySelector('+JSON.stringify(s)+')';
async function click(sel,portion=0.5){
 const xy=await js('(()=>{const e='+Q(sel)+';if(!e||e.disabled)return null;e.scrollIntoView({block:"nearest",inline:"nearest"});const b=e.getBoundingClientRect();const x=b.left+b.width*'+portion+',y=b.top+b.height/2;return e.contains(document.elementFromPoint(x,y))?{x,y}:null})()');
 assert.ok(xy,'不可点击 '+sel);
 for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{type,...xy,button:'left',clickCount:1});
}
async function boot(){
 const bin=path.resolve(root,'../代码库/制作引擎/node_modules/.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
 const graphics=[];
 chrome=cp.spawn(bin,[...graphics,'--headless=new','--remote-debugging-pipe','--user-data-dir='+path.join(tmp,'配置'),'--disk-cache-dir='+path.join(tmp,'缓存'),'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--disable-breakpad','--disable-default-apps','--host-resolver-rules=MAP * ~NOTFOUND','--mute-audio','about:blank'],{
  cwd:tmp,env:{HOME:tmp,TMPDIR:tmp,LANG:'zh_CN.UTF-8',PATH:'/usr/bin:/bin'},stdio:['ignore','ignore','pipe','pipe','pipe']});
 chrome.stderr.on('data',b=>tail=(tail+b.toString()).slice(0,3000));
 chrome.on('exit',code=>{exited=true;for(const done of pending.values())done({error:{message:'退出 '+code+' '+tail.slice(0,1400)}});pending.clear()});
 chrome.stdio[3].on('error',()=>{});
 chrome.stdio[4].setEncoding('utf8');
 chrome.stdio[4].on('data',b=>{
  buffer+=b;let i;
  while((i=buffer.indexOf('\0'))>=0){
   const m=JSON.parse(buffer.slice(0,i));buffer=buffer.slice(i+1);
   if(m.id){pending.get(m.id)?.(m);pending.delete(m.id)}
   if(m.method==='Network.requestWillBeSent'&&!/^(file:|data:|about:)/.test(m.params.request.url))record.非本地请求++;
   if(m.method==='Runtime.exceptionThrown')record.异常.push(m.params.exceptionDetails.exception?.description?.split('\n')[0]||'页面脚本错误');
   if(m.method==='Page.javascriptDialogOpening')record.异常.push('非预期对话框');
  }
 });
 record.浏览器=(await send('Browser.getVersion')).product;log('浏览器',record.浏览器);
 await send('Browser.setDownloadBehavior',{behavior:'deny'});
 const targets=(await send('Target.getTargets')).targetInfos;
 mainId=targets.find(x=>x.type==='page'&&x.url==='about:blank')?.targetId;
 if(!mainId)mainId=(await send('Target.createTarget',{url:'about:blank'})).targetId;
 sid=(await send('Target.attachToTarget',{targetId:mainId,flatten:true})).sessionId;
 for(const domain of ['Page','Network','Runtime'])await send(domain+'.enable');
 await send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
 await send('Network.setBlockedURLs',{urls:['http://*','https://*','ws://*','wss://*']});
 await viewport(1440,960);
 const nav=await send('Page.navigate',{url:entry});assert.ok(!nav.errorText,nav.errorText);
 await until('document.querySelectorAll(".film").length===5 && document.querySelector("video").readyState>=1 && [...document.images].every(x=>x.naturalWidth>0)','五部影片与初始媒体');
 await waitMs(240);
 assert.equal(await js('navigator.onLine'),false);
 record.页面离线=true;
 const gpu=(await send('SystemInfo.getInfo',{},null)).gpu;
 record.图形={参数:graphics,合成:gpu.featureStatus.gpu_compositing,解码:gpu.featureStatus.video_decode,光栅化:gpu.featureStatus.rasterization};
 log('图形状态',JSON.stringify(record.图形))
}
async function run(){
 log(record.启动,path.basename(dest),record.入口摘要);
 await boot();
 const context={season,root,record,entry,mainId,log,js,send,until,click,snap,viewport,hash,waitMs};
 if(control)await require('./原片对照.cjs')(context);
 else if(full)await require('./通播.cjs')(context);
 else{
  await snap('桌面片单');
  await viewport(390,844);await snap('窄屏片单');
  if(!preview)await require('./交互.cjs')(context)
 }
 assert.equal(hash(index),record.入口摘要);assert.deepEqual(record.异常,[]);assert.equal(record.非本地请求,0);
}
(async()=>{
 try{await run();record.结论=preview?'试排完成':control?'首片原片直开自动播至片尾':season?'四季单片播至片尾，未作人工视听':full?'五片均自动播至片尾，未作人工视听':'五片入口中四季双视口自动交互通过，未作人工视听';log(record.结论)}
 catch(e){record.结论='中止';record.错误=e.stack;log(record.错误);process.exitCode=1}
 finally{
  if(chrome&&!exited){
   try{await send('Browser.close',{},null)}catch{}
   if(!exited)await Promise.race([once(chrome,'exit'),waitMs(1600)]);
   if(!exited){chrome.kill('SIGTERM');await waitMs(500)}
  }
  if(exited){await waitMs(200);fs.rmSync(tmp,{recursive:true,force:true,maxRetries:3})}
  record.结束=new Date().toISOString();record.已退出=exited;
  fs.writeFileSync(path.join(dest,'实测.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'})
 }
})();
