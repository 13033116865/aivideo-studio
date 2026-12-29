const fs=require("node:fs"),path=require("node:path"),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,"../..");
const {openBrowser}=require(path.join(root,"../代码库/制作引擎/node_modules/@remotion/renderer"));
(async()=>{
 const [browserExecutable,folder]=process.argv.slice(2);
 if(!folder.startsWith(root+"/")||folder!==fs.realpathSync(folder))throw Error("目录越界");
 const browser=await openBrowser("chrome",{browserExecutable,onBrowserDownload:()=>{throw Error("禁止下载")},logLevel:"warn"});
 try{
  const page=await browser.newPage({context:()=>null,logLevel:"warn",indent:false,pageIndex:0,onBrowserLog:null,onLog:()=>{}});
  await page.setViewport({width:1210,height:380,deviceScaleFactor:1});
  await page.goto({url:pathToFileURL(path.join(folder,"本地实验.html")).href,timeout:10000});
  const metrics=await page.evaluate(async()=>{await document.fonts.ready; return [document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.body.innerText]});
  if(metrics[0]>1210||metrics[1]>380||!metrics[2].includes('PreparedRequest'))throw Error("本地页排版或输出异常"+JSON.stringify(metrics));
  const {value:{data}}=await page._client().send("Page.captureScreenshot",{format:"png",fromSurface:true});
  fs.writeFileSync(path.join(folder,"本地实验.png"),Buffer.from(data,"base64"),{flag:"wx"});
  console.log(JSON.stringify(metrics));
 }finally{await browser.close({silent:true})}
})().catch(e=>{console.error(e);process.exitCode=1})
