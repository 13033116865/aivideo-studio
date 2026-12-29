// 只读取既有四季合成的元数据。不渲染、不下载浏览器。
const fs=require('node:fs'), path=require('node:path'),os=require('node:os');
const base=path.resolve(__dirname,'../..'),backend=path.join(base,'改稿试制');
const engine=path.join(base,'代码库/制作引擎'),mods=path.join(engine,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {selectComposition}=require(path.join(mods,'@remotion/renderer'));
const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
(async()=>{
 const dir=os.tmpdir();
 if(path.dirname(dir)!==__dirname||!path.basename(dir).startsWith('临时参数')||fs.realpathSync(dir)!==dir)throw Error('隔离范围不符');
 const c=JSON.parse(fs.readFileSync(path.join(backend,'试制任务/任务ccf51c252df062feb2e490ec3ef90ee0/时间轴.json')));
 const pub=path.join(dir,'空素材');fs.mkdirSync(pub);
 const serveUrl=await bundle({entryPoint:path.join(backend,'程序/合成.jsx'),rootDir:engine,publicDir:pub,
   outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,
   webpackOverride:b=>({...b,devtool:false,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
 console.log('开始只读解析');
 const opt={browserExecutable,serveUrl,inputProps:{配置:c},id:'SeasonDraft',logLevel:'verbose',timeoutInMilliseconds:35000,
   onBrowserDownload:()=>{throw Error('禁止下载浏览器')}};
 const r=await selectComposition(opt);
 console.log('合成参数读取成功',r.id,r.width,r.height,r.fps,r.durationInFrames);
})().catch(e=>{console.error(String(e.stack).slice(0,1800));process.exitCode=1});
