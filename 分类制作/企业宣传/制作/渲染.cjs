const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {根,栈,模块,核对,选项,渲染}=require('./本地工具.cjs');
const {bundle}=require(path.join(模块,'@remotion/bundler'));
(async()=>{
 const [data,src,d,mode]=process.argv.slice(2);
 [data,src,d].forEach(核对);
 const 轴=JSON.parse(fs.readFileSync(data,'utf8'));
 if(!Number.isInteger(轴.总帧)||轴.总帧<1||轴.总帧>1200)throw Error('帧数超限');
 const files=fs.readdirSync(src);
 if(files.length!==Object.keys(轴.纹理).length)throw Error('纹理数不符');
 for(const n of files){
   const p=核对(path.join(src,n));
   if(!/^(画面\d+|落版|字带\d+)\.(png|jpeg|jpg)$/.test(n)||fs.statSync(p).nlink!==1||
    crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')!==轴.纹理[n])throw Error('纹理未核准');
 }
 const serveUrl=await bundle({entryPoint:path.resolve(__dirname,'合成.jsx'),rootDir:栈,publicDir:src,outDir:path.join(d,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,webpackOverride:b=>({...b,resolve:{...b.resolve,modules:[模块,'node_modules']}})});
 const opt={...选项,serveUrl,inputProps:{轴},timeoutInMilliseconds:45000};
 const composition=await 渲染.selectComposition({...opt,id:'Film'});
 const args={...opt,composition,overwrite:false};
 if(mode==='预览'){
  for(const m of 轴.镜头)await 渲染.renderStill({...args,frame:m.首帧+Math.floor(m.帧数*.54),output:path.join(d,'预览'+m.序+'.png'),imageFormat:'png',scale:.5});
 }else{
  let old=-1;
  await 渲染.renderMedia({...args,outputLocation:path.join(d,'画面.mp4'),codec:'h264',pixelFormat:'yuv420p',imageFormat:'jpeg',jpegQuality:96,crf:16,concurrency:2,muted:true,isProduction:false,
    onProgress:({progress,renderedFrames})=>{const q=Math.floor(progress*10);if(q>old){console.log('进度',q*10,renderedFrames);old=q}}});
 }
 console.log('合成',composition.id,composition.durationInFrames);
})().catch(e=>{console.error(e);process.exitCode=1});
