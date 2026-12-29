'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..'),stable=path.resolve(root,'../../代码库/制作引擎'),mods=path.join(stable,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {selectComposition,renderFrames}=require(path.join(mods,'@remotion/renderer'));
const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const onBrowserDownload=()=>{throw Error('禁止下载浏览器')};
const input=path.resolve(root,'../../跨主题验证/生产任务/任务e0c840c685374abeb99e084be25d79b3/10号视频剪辑师第1次/成片.mp4');
const [dir,mode]=process.argv.slice(2);
const check=p=>{
  if(!p.startsWith(root+'/缓存/')||p!==fs.realpathSync(p))throw Error('暂存路径越界');
};
(async()=>{
  check(dir);
  if(process.env['多画幅隔离']!=='启用'||os.tmpdir()!==root+'/缓存'||!['样帧','生产','双倍样帧'].includes(mode))throw Error('使用隔离入口');
  const cfg=path.join(dir,'排版.json');check(cfg);
  const c=JSON.parse(fs.readFileSync(cfg,'utf8'));
  if(c.总帧!==1064||![1080,1920].includes(c.高))throw Error('规格错误');
  const full=mode==='生产',scale=mode==='双倍样帧'?2:1;
  const pub=path.join(dir,'空素材');fs.mkdirSync(pub);
  const serveUrl=await bundle({entryPoint:path.join(__dirname,'合成.jsx'),rootDir:stable,publicDir:pub,
    outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,
    webpackOverride:b=>({...b,devtool:false,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
  const marks=new Map();
  const opt={browserExecutable,serveUrl,inputProps:{配置:c},onBrowserDownload,logLevel:'error',timeoutInMilliseconds:45000,
    onBrowserLog:({text})=>{if(text.startsWith('排版测量')){const a=JSON.parse(text.slice(4));marks.set(a.帧,a)}}};
  const composition=await selectComposition({...opt,id:'Seasons'});
  if(composition.width!==1080||composition.height!==c.高||composition.fps!==24||composition.durationInFrames!==1064)throw Error('合成参数异常');
  // 双倍只做无损样帧。全长单页合成，管道写入完成才请求下一帧。
  const frames=full?undefined:(scale===2?[247]:c.镜头.map(m=>m.首帧+Math.floor(m.帧数/2)));
  let i=0,enc,exit;
  if(full){
    enc=spawn('/opt/homebrew/bin/ffmpeg',['-nostdin','-v','error','-xerror','-n','-filter_threads','1','-threads','1','-f','image2pipe','-framerate','24','-c:v','mjpeg','-i','pipe:0','-threads','1','-i',input,
      '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-metadata','title=为什么会有四季 · 内部测试 · 仅限本人私用非商业评估',
      '-c:v','libx264','-threads:v','1','-preset','veryfast','-crf','16','-maxrate','11M','-bufsize','16M',
      '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','90000',
      '-c:a','copy','-movie_timescale','48000','-movflags','+faststart',path.join(dir,'临时.mp4')],{stdio:['pipe','ignore','inherit']});
    exit=new Promise(r=>{enc.on('close',r);enc.on('error',()=>r(1))});
    enc.stdin.on('error',err=>console.error('管道错误',err.message));
  }
  try{
    await renderFrames({...opt,composition,outputDir:null,frames,scale,concurrency:1,offthreadVideoThreads:1,
      imageFormat:full?'jpeg':'png',...(full?{jpegQuality:98}:{}),muted:true,isProduction:false,
      onStart:()=>console.log(mode,1080*scale,c.高*scale,'并发 1'),onFrameUpdate:()=>{},
      onFrameBuffer:async(buffer,f)=>{
        if(f!==(full?i:frames[i]))throw Error('帧顺序异常 '+f+' '+i);
        if(full){
          await new Promise((resolve,reject)=>enc.stdin.write(buffer,err=>err?reject(err):resolve()));
        }else fs.writeFileSync(path.join(dir,'样帧'+f+'.png'),buffer,{flag:'wx'});
        i++;if(i%120===0)console.log('已送编码',i);
      }});
    if(full){enc.stdin.end();if(await exit!==0)throw Error('编码失败')}
    if(i!==(full?1064:frames.length))throw Error('缺帧');
    const lines=[...marks.values()].sort((a,b)=>a.帧-b.帧);
    fs.writeFileSync(path.join(dir,'文字边界.json'),JSON.stringify(lines,null,1));
    console.log('完成',i,'帧，排版测量',lines.length);
    if(lines.length!==(full?30:frames.length))throw Error('缺少浏览器排版测量');
  }finally{if(enc&&enc.exitCode===null)enc.kill()}
})().catch(err=>{console.error(err);process.exitCode=1});
