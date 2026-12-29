const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..'),dir=process.argv[2];
if(process.env['多画幅隔离']!=='启用'||dir!==fs.realpathSync(dir)||!dir.startsWith(root+'/缓存/横屏样帧'))throw Error('隔离路径错误');
const stable=path.resolve(root,'../../代码库/制作引擎'),mods=path.join(stable,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {selectComposition,renderStill}=require(path.join(mods,'@remotion/renderer'));
const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
(async()=>{
  const pub=path.join(dir,'空素材');fs.mkdirSync(pub);
  const upstream=path.resolve(root,'../../跨主题验证');
  const c=JSON.parse(fs.readFileSync(path.join(upstream,'生产任务/任务e0c840c685374abeb99e084be25d79b3/10号视频剪辑师第1次/时间轴.json'),'utf8'));
  if(c.模板!=='日照实验'||c.总帧!==1064)throw Error('模板错误');
  const serveUrl=await bundle({entryPoint:path.join(upstream,'候选程序/画面/合成.jsx'),rootDir:stable,
    publicDir:pub,outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,
    webpackOverride:b=>({...b,devtool:false,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
  const opt={browserExecutable,serveUrl,inputProps:{配置:c},logLevel:'error',onBrowserDownload:()=>{throw Error('禁止下载')}};
  const composition=await selectComposition({...opt,id:'01'});
  await renderStill({...opt,composition,frame:247,scale:2,imageFormat:'png',overwrite:false,output:path.join(dir,'样帧247.png')});
  console.log('内部测试 · 原始横版 SVG 与字体在双倍分辨率直接渲染第 247 帧，未使用成片放大。');
})().catch(e=>{console.error(e);process.exitCode=1});
