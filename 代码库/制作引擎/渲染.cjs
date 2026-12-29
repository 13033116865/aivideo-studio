const {bundle}=require('@remotion/bundler');
const {renderMedia,selectComposition,renderStill,ensureBrowser}=require('@remotion/renderer');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const 根=path.resolve(__dirname,'../..');
const 限定=(p)=>{
 const b=fs.realpathSync(p);
 if(!b.startsWith(根+path.sep)||path.resolve(p)!==b)throw Error('路径不属于项目或含链接');
 return b
};
const 拒绝=()=>{throw Error('离线渲染缺少配套浏览器，请先在项目内准备')};
async function 主程序(){
 const [数据,素材,目录,模式]=process.argv.slice(2);
 const 临时=限定(目录);
 const 输入=JSON.parse(fs.readFileSync(限定(数据),'utf8'));
 if(!Number.isInteger(输入.总帧)||输入.总帧<1||输入.总帧>1440)throw Error('帧预算越界');
 if(fs.readdirSync(限定(素材)).sort().join()!==['星野.png','月岩.png','地球.png'].sort().join())throw Error('素材清单不符');
 for(const f of fs.readdirSync(素材))限定(path.join(素材,f));
 限定(os.tmpdir());
 const browserExecutable=限定(path.resolve(__dirname,'node_modules/.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell'));
 const browser=await ensureBrowser({browserExecutable,onBrowserDownload:拒绝});
 限定(browser.path);
 const serveUrl=await bundle({entryPoint:path.resolve(__dirname,'合成.jsx'),publicDir:素材,outDir:path.join(临时,'打包'),enableCaching:false});
 const opt={browserExecutable,serveUrl,inputProps:{配置:输入},onBrowserDownload:拒绝,logLevel:'warn',timeoutInMilliseconds:45000};
 const composition=await selectComposition({...opt,id:'01'});
 const args={...opt,composition,overwrite:false};
 if(模式==='预览'){
  for(const m of 输入.镜头){
   await renderStill({...args,frame:m.首帧+Math.floor(m.帧数*.58),output:path.join(临时,'画面'+m.序+'.png'),imageFormat:'png',scale:.5});
  }
 }else{
 let 上次=-1;
 await renderMedia({...args,outputLocation:path.join(临时,'画面.mp4'),codec:'h264',pixelFormat:'yuv420p',imageFormat:'jpeg',jpegQuality:95,crf:17,concurrency:4,muted:true,isProduction:false,
 onProgress:({progress,renderedFrames})=>{const p=Math.floor(progress*10);if(p>上次){console.log('进度',p*10,renderedFrames);上次=p;}}});
 }
 console.log('已完成',composition.id,composition.durationInFrames);
}
主程序().catch(e=>{console.error(e);process.exitCode=1});
