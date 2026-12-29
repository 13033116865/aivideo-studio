const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..'),base=path.resolve(root,'../代码库/制作引擎'),mods=path.join(base,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {ensureBrowser,selectComposition,renderStill,renderMedia}=require(path.join(mods,'@remotion/renderer'));
(async()=>{
 const [d,mode,browserExecutable]=process.argv.slice(2),src=path.join(d,'素材');
 const safe=p=>{if(!p.startsWith(root+'/作品/')||fs.realpathSync(p)!==p)throw Error('作品目录越界')};
 safe(d);safe(src);
 if(!['预览','制作'].includes(mode)||!process.env.STUDIO_PRIVATE)throw Error('非授权调用');
 const c=JSON.parse(fs.readFileSync(path.join(d,'时间轴.json'),'utf8'));
 if(!Number.isInteger(c.总帧)||c.总帧<1||c.总帧>1440)throw Error('时长超限');
 const names=['本机实截.png'];
 if(names.sort().join()!=fs.readdirSync(src).sort().join())throw Error('非核准素材');
 for(const f of names)safe(path.join(src,f));
 const onBrowserDownload=()=>{throw Error('禁止下载')};
 await ensureBrowser({browserExecutable,onBrowserDownload});
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'合成.jsx'),rootDir:base,publicDir:src,outDir:path.join(d,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,webpackOverride:b=>({...b,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
 const layout=new Map();
 const onBrowserLog=msg=>{if(msg.text.startsWith('BOX|')){const r=JSON.parse(msg.text.slice(4));layout.set(r.镜,r)}};
 const opt={browserExecutable,serveUrl,inputProps:{配置:c},onBrowserDownload,onBrowserLog,logLevel:'warn',timeoutInMilliseconds:40000};
 const composition=await selectComposition({...opt,id:'Study'});
 const args={...opt,composition,overwrite:false};
 if(mode==='预览'){
  for(const m of c.镜头)await renderStill({...args,frame:m.首帧+Math.floor(.69*m.帧数),output:path.join(d,'预览'+(m.序+1)+'.png'),imageFormat:'png'});
 }else{
  const pass=JSON.parse(fs.readFileSync(path.join(root,'运行记录/正式渲染凭据.json'),'utf8'));
  if(pass.作品!==path.basename(d))throw Error('无有效凭据');
  fs.writeFileSync(path.join(root,'运行记录/单次开始.json'),JSON.stringify({作品:pass.作品,时间:new Date().toISOString()}),{flag:'wx'});
  let prev=-1;
  await renderMedia({...args,outputLocation:path.join(d,'画面.mp4'),codec:'h264',pixelFormat:'yuv420p',imageFormat:'jpeg',jpegQuality:96,crf:17,concurrency:1,offthreadVideoThreads:1,disallowParallelEncoding:true,ffmpegOverride:({args})=>[...args.slice(0,-1),'-threads:v','2',args.at(-1)],muted:true,isProduction:false,
    onProgress:({progress,renderedFrames})=>{const step=Math.floor(progress*10);if(step>prev){console.log('进度',step*10,renderedFrames);prev=step}}});
 }
 const data={正常:layout.size===c.镜头.length,镜头:[...layout.values()]};
 fs.writeFileSync(path.join(d,'版面.json'),JSON.stringify(data,null,2),{flag:'wx'});
 if(!data.正常)throw Error('版面测量缺失 '+layout.size);
 console.log('已完成',mode,composition.durationInFrames);
})().catch(e=>{console.error(e);process.exitCode=1});
