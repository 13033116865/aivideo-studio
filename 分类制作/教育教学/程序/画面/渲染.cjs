const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const root=path.resolve(__dirname,'../..'),stable=path.resolve(root,'../../代码库/制作引擎'),mods=path.join(stable,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {renderMedia,selectComposition,renderStill,ensureBrowser}=require(path.join(mods,'@remotion/renderer'));
const check=p=>{if(!(p.startsWith(root+'/')&&p===fs.realpathSync(p)))throw Error('作品路径异常');return p};
(async()=>{
 const [src,d,mode]=process.argv.slice(2);
 [src,d,os.tmpdir()].forEach(check);
 if(process.env['教学隔离']!=='启用'||![root+'/生产任务/',root+'/验证记录/'].some(k=>d.startsWith(k)))throw Error('工作区错误');
 const c=JSON.parse(fs.readFileSync(check(path.join(d,'时间轴.json')),'utf8'));
 if(!Number.isInteger(c.总帧)||c.总帧<1||c.总帧>1440||c.镜头.length!==11)throw Error('帧数或镜头超限');
 const files=fs.readdirSync(src);
 if(files.length!==11||files.some(n=>!/^([一-龥0-9]+)\.png$/.test(n)))throw Error('素材异常');
 for(const n of files)check(path.join(src,n));
 const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
 const onBrowserDownload=()=>{throw Error('无浏览器，禁止下载')};
 await ensureBrowser({browserExecutable,onBrowserDownload});
 const out=fs.mkdtempSync(path.join(os.tmpdir(),'制作'));
 try{
 const serveUrl=await bundle({entryPoint:path.resolve(__dirname,'合成.jsx'),rootDir:stable,publicDir:src,outDir:path.join(out,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,webpackOverride:(b)=>({...b,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
 const opt={browserExecutable,serveUrl,inputProps:{配置:c},onBrowserDownload,logLevel:'warn',timeoutInMilliseconds:35000};
 const composition=await selectComposition({...opt,id:'Reading'});
 const args={...opt,composition,overwrite:false};
 if(mode==='预览'){
   for(const m of c.镜头)await renderStill({...args,frame:m.首帧+Math.floor(m.帧数*.72),output:path.join(d,'预览'+(m.序+1)+'.png'),imageFormat:'png',scale:.5});
 }else if(mode==='正式'){
   let old=-1;
   await renderMedia({...args,outputLocation:path.join(d,'画面.mp4'),codec:'h264',pixelFormat:'yuv420p',imageFormat:'jpeg',jpegQuality:96,crf:16,concurrency:1,muted:true,isProduction:false,
    onProgress:({progress,renderedFrames})=>{const q=Math.floor(progress*10);if(q>old){console.log('进度',q*10,renderedFrames);old=q}}});
 }else throw Error('未指定模式');
 console.log('已完成',composition.id,composition.durationInFrames);
 }finally{fs.rmSync(out,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
