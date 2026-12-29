const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const root=path.resolve(__dirname,'..'),mods=path.resolve(root,'../代码库/制作引擎/node_modules');
const {openBrowser}=require(path.join(mods,'@remotion/renderer'));
(async()=>{
 const [chrome,d]=process.argv.slice(2);
 if(!d.startsWith(root+'/作品/')||d!==fs.realpathSync(d))throw Error('目录异常');
 const browser=await openBrowser('chrome',{browserExecutable:chrome,onBrowserDownload:()=>{throw Error('禁止下载')},logLevel:'warn'});
 try{
 const page=await browser.newPage({context:()=>null,logLevel:'warn',indent:false,pageIndex:0,onBrowserLog:null,onLog:()=>{}});
 await page.setViewport({width:1560,height:440,deviceScaleFactor:1});
 await page.goto({url:pathToFileURL(path.join(d,'运行输出.html')).href,timeout:12000});
 const m=await page.evaluate(async()=>{await document.fonts.ready;const p=document.querySelector('pre');return {宽:document.documentElement.scrollWidth,高:document.documentElement.scrollHeight,行宽:p.scrollWidth,边界:p.clientWidth,原文:p.textContent}});
 console.log(JSON.stringify(m));
 if(m.宽>1560||m.高>440||m.行宽>m.边界||m.原文!==fs.readFileSync(path.join(d,'标准输出.txt'),'utf8').trimEnd())throw Error('输出与页面不符或版面越界');
 const {value:{data}}=await page._client().send('Page.captureScreenshot',{format:'png',fromSurface:true});
 fs.writeFileSync(path.join(d,'素材/本机实截.png'),Buffer.from(data,'base64'),{flag:'wx'});
 }finally{await browser.close({silent:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
