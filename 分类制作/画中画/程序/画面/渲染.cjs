const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),engine=path.resolve(root,'../../代码库/制作引擎'),modules=path.join(engine,'node_modules');
const {bundle}=require(path.join(modules,'@remotion/bundler'));
const {renderMedia,selectComposition,ensureBrowser}=require(path.join(modules,'@remotion/renderer'));
(async()=>{
 const dir=process.argv[2];
 if(!dir.startsWith(root+'/生产任务/')||fs.realpathSync(dir)!==dir||process.env['画中画隔离']!=='启用')throw Error('非隔离工作区');
 const cfg=JSON.parse(fs.readFileSync(path.join(dir,'画面参数.json'),'utf8'));
 if(!Number.isInteger(cfg.总帧)||cfg.总帧<1||cfg.总帧>1152)throw Error('帧数超限');
 const browserExecutable=path.join(modules,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
 const onBrowserDownload=()=>{throw Error('禁下载')};
 await ensureBrowser({browserExecutable,onBrowserDownload});
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'讲堂.jsx'),rootDir:engine,publicDir:path.join(dir,'空素材'),outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,webpackOverride:w=>({...w,resolve:{...w.resolve,modules:[modules,'node_modules']}})});
 const opts={serveUrl,browserExecutable,onBrowserDownload,timeoutInMilliseconds:42000,inputProps:{配置:cfg},logLevel:'warn'};
 const composition=await selectComposition({...opts,id:'classroom'});
 await renderMedia({...opts,composition,outputLocation:path.join(dir,'主版.mp4'),codec:'h264',pixelFormat:'yuv420p',crf:15,jpegQuality:95,concurrency:2,muted:true,isProduction:false,overwrite:false});
 console.log(composition.id,composition.durationInFrames)
})().catch(e=>{console.error(e);process.exitCode=1})
