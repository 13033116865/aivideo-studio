const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'),mods=path.resolve(root,'../代码库/制作引擎/node_modules');
const {openBrowser}=require(path.join(mods,'@remotion/renderer'));
const check=(ok,why)=>{if(!ok)throw Error(why)};
(async()=>{
 const d=fs.mkdtempSync(path.join(root,'运行记录/看片验证'));
 console.log(d);
 const chrome=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
 const file=path.join(root,'分镜看片.html'),doc=fs.readFileSync(file,'utf8');
 const clip=JSON.parse(fs.readFileSync(path.join(root,'运行记录/正式渲染凭据.json'))).作品;
 check(/^制作[0-9a-f]{22}$/.test(clip),'作品编号不符');
 const dir=path.join(root,'作品',clip);
 const seq=JSON.parse(fs.readFileSync(path.join(dir,'时间轴.json')));
 const frames=[...doc.matchAll(/^\[(\d+),'/gm)].map(x=>Number(x[1]));
 check(JSON.stringify(seq.镜头.map(x=>x.首帧))===JSON.stringify(frames),'章节与字幕不符');
 const urls=[...doc.matchAll(/(?:href|poster|src)="([^"]+)"/g)].map(x=>x[1]);
 for(const url of urls)check(fs.realpathSync(path.join(root,url)).startsWith(root+'/'),'非本机资源');
 const browser=await openBrowser('chrome',{browserExecutable:chrome,onBrowserDownload:()=>{throw Error('禁止下载')},logLevel:'warn'});
 try{
  const page=await browser.newPage({context:()=>null,logLevel:'warn',indent:false,pageIndex:0,onBrowserLog:null,onLog:()=>{}});
  await page.setViewport({width:1440,height:930,deviceScaleFactor:1});
  await page.goto({url:pathToFileURL(file).href,timeout:10000});
  const report=await page.evaluate(async()=>{
   await document.fonts.ready;
   const v=document.querySelector('video'),bs=[...document.querySelectorAll('button')];
   v.muted=true;
   const tick=()=>new Promise(res=>setTimeout(res,35));
   for(let n=0;n<80&&v.readyState<1&&!v.error;n++)await tick();
   const r={视口:innerWidth,页面宽:document.documentElement.scrollWidth,视频:[v.videoWidth,v.videoHeight,v.duration],错误:v.error?.message,章节:bs.length,跳转:[]};
   if(v.readyState===0)return r;
   for(let i=0;i<bs.length;i++){
    bs[i].click();
    for(let n=0;n<50&&(v.seeking||v.readyState<2||bs[i].getAttribute('aria-current')!=='true');n++)await tick();
    await new Promise(resolve=>setTimeout(resolve,190));v.pause();await tick();
    r.跳转.push([i+1,v.currentTime,bs[i].getAttribute('aria-current'),v.readyState]);
   }
   return r;
  });
  console.log(report);
  const {value:{data}}=await page._client().send('Page.captureScreenshot',{format:'png',fromSurface:true});
  fs.writeFileSync(path.join(d,'看片页.png'),Buffer.from(data,'base64'),{flag:'wx'});
  const valid=report.章节===frames.length&&report.页面宽<=report.视口&&report.视频[0]===1920&&report.视频[1]===1080&&Math.abs(report.视频[2]-seq.总帧/24)<.045&&report.跳转.length===frames.length&&report.跳转.every(([i,t,active,ready])=>Math.abs(t-frames[i-1]/24)<.5&&active==='true'&&ready>=2);
  fs.writeFileSync(path.join(d,'验证.json'),JSON.stringify({章节首帧:frames,资源:urls,浏览器:report,通过:valid,声音:'静音跳转，不作听审'},null,2),{flag:'wx'});
  check(valid,'跳播或画面检查未通过');
 }finally{await browser.close({silent:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
