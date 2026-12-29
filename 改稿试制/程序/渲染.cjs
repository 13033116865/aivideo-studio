'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),stable=path.resolve(root,'../代码库/制作引擎'),mods=path.join(stable,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {selectComposition,renderFrames}=require(path.join(mods,'@remotion/renderer'));
const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const dir=process.argv[2];
(async()=>{
 if(process.env['试制隔离']!=='启用'||os.tmpdir()!==root+'/缓存'||!dir.startsWith(root+'/缓存/试制')||dir!==fs.realpathSync(dir))throw Error('路径不符');
 const out=path.join(dir,'候选'),c=JSON.parse(fs.readFileSync(path.join(out,'时间轴.json'),'utf8'));
 if(!Number.isInteger(c.总帧)||c.总帧>1440||c.总帧<240||c.镜头.length!==10||c.模板!=='日照实验')throw Error('帧数或模板不符');
 const pub=path.join(dir,'空素材');fs.mkdirSync(pub);
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'合成.jsx'),rootDir:stable,publicDir:pub,
   outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,
   webpackOverride:b=>({...b,devtool:false,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
 const marks=new Map(),opt={browserExecutable,serveUrl,inputProps:{配置:c},logLevel:'error',timeoutInMilliseconds:35000,
   onBrowserDownload:()=>{throw Error('禁止下载浏览器')},
   onBrowserLog:({text})=>{if(text.startsWith('版面')){const a=JSON.parse(text.slice(2));marks.set(a.帧,a)}}};
 const composition=await selectComposition({...opt,id:'SeasonDraft'});
 if(composition.width!==1920||composition.height!==1080||composition.fps!==24||composition.durationInFrames!==c.总帧)throw Error('合成参数异常');
 const pipe=spawn('/opt/homebrew/bin/ffmpeg',['-nostdin','-v','error','-xerror','-n','-filter_threads','1','-threads','1',
   '-f','image2pipe','-framerate','24','-c:v','mjpeg','-i','pipe:0','-threads','1','-i',path.join(out,'旁白.wav'),
   '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-metadata','title=为什么会有四季 · 内部审片版 · 改稿待核',
   '-c:v','libx264','-threads:v','1','-preset','veryfast','-crf','16','-maxrate','10M','-bufsize','14M',
   '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1',
   '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','90000',
   '-c:a','aac','-b:a','160k','-ar','48000','-af','loudnorm=I=-17:TP=-1.8:LRA=9,aresample=48000,apad=whole_len='+c.总帧*2000+',atrim=end_sample='+c.总帧*2000+',asetpts=N/SR/TB',
   '-movie_timescale','48000','-movflags','+faststart',path.join(out,'成片.mp4')],{stdio:['pipe','ignore','inherit']});
 const ended=new Promise(r=>{pipe.on('close',r);pipe.on('error',()=>r(1))});
 pipe.stdin.on('error',()=>console.error('编码管道已停止'));
 let i=0;
 try{
  await renderFrames({...opt,composition,outputDir:null,concurrency:1,offthreadVideoThreads:1,imageFormat:'jpeg',jpegQuality:98,
   muted:true,isProduction:false,onStart:()=>console.log('横屏 1920×1080 24fps 并发1 目标帧数',c.总帧),onFrameUpdate:()=>{},
   onFrameBuffer:async(buffer,n)=>{
    if(n!==i)throw Error('帧序异常');
    await new Promise((resolve,reject)=>pipe.stdin.write(buffer,err=>err?reject(err):resolve()));
    if(++i%120===0)console.log('已编码输入',i);
   }});
  pipe.stdin.end();
  if(await ended!==0||i!==c.总帧||marks.size!==30)throw Error('编码或版面测量不完整');
  fs.writeFileSync(path.join(out,'排版.json'),JSON.stringify([...marks.values()].sort((a,b)=>a.帧-b.帧),null,2),{flag:'wx'});
  console.log('结束',i,'帧，首中末排版记录',marks.size);
 }finally{if(pipe.exitCode===null)pipe.kill()}
})().catch(e=>{console.error('渲染器失败',String(e.message).slice(0,95));process.exitCode=1});
