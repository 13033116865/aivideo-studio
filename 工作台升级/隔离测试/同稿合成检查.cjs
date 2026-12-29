// 只作 bundle + selectComposition。以失败稿和两次一致的逐镜帧数恢复元数据，不调用出片接口。
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const base=path.resolve(__dirname,'../..'),backend=path.join(base,'改稿试制');
const engine=path.join(base,'代码库/制作引擎'),mods=path.join(engine,'node_modules');
const {bundle}=require(path.join(mods,'@remotion/bundler'));
const {selectComposition}=require(path.join(mods,'@remotion/renderer'));
const browserExecutable=path.join(mods,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const read=(...p)=>fs.readFileSync(path.join(...p),'utf8');
const task='任务a1fe8856b113a4dcfcd5648a1ac6410e';
function metadata(){
 const logs=[1,2].map(i=>read(backend,'运行记录',task,'尝试'+i,'运行.log').trim().split('\n').map(s=>JSON.parse(s)).find(m=>m.事件==='完成十句旁白'));
 let frames=logs[0].镜帧;
 assert.deepEqual(frames,logs[1].镜帧);
 const data=['浏览器实测OzEqEW','浏览器实测E9Ej9f'].map(f=>JSON.parse(read(__dirname,'候选草稿',f,'导出稿277959a32f03b6f7e400208f.json')));
 assert.deepEqual(data[0],data[1]);
 const p=data[0];assert.equal(p.id,'d0a36b9f0cc54bf1c');assert.equal(p.rev,9);assert.equal(p.version,2);
 const c=JSON.parse(read(backend,'试制任务/任务ccf51c252df062feb2e490ec3ef90ee0/时间轴.json'));
 const audio=path.join(os.tmpdir(),'实测时码.json');
 if(fs.existsSync(audio)){
   const a=JSON.parse(read(audio));
   frames=a.时码.map(m=>m.帧数);p.lines=a.时码.map(m=>[m.口播,m.字幕.text]);
   assert.deepEqual(p.lines.slice(0,2),JSON.parse(read(__dirname,'新稿两镜.json')));
 }
 let n=0;
 c.镜头.forEach((m,i)=>{
   if(i>=2)assert.deepEqual([m.口播,m.字幕.text],p.lines[i]);
   m.改动=i===0||(i===1&&fs.existsSync(audio));m.首帧=n;m.帧数=frames[i];m.口播=p.lines[i][0];m.文案=m.字幕.text=p.lines[i][1];
   m.字幕.startMs=Math.round(n*1000/24);n+=frames[i];m.字幕.endMs=Math.round(n*1000/24)
 });
 assert.equal(n,fs.existsSync(audio)?JSON.parse(read(audio)).总帧:1046);c.总帧=n;return c;
}
(async()=>{
 const dir=os.tmpdir(),c=metadata();
 assert.ok(dir===path.join(__dirname,'../诊')||(path.dirname(dir)===__dirname&&path.basename(dir).startsWith('临时参数')));assert.equal(fs.realpathSync(dir),dir);
 assert.equal(fs.realpathSync(browserExecutable),browserExecutable);
 const icu=path.join(path.dirname(browserExecutable),'icudtl.dat');
 console.log('环境',process.version,process.arch,'临时根字节',Buffer.byteLength(dir),'ICU字节',fs.statSync(icu).size,'预期帧',c.总帧);
 const pub=path.join(dir,'空素材');fs.mkdirSync(pub);
 const serveUrl=await bundle({entryPoint:path.join(backend,'程序/合成.jsx'),rootDir:engine,publicDir:pub,
   outDir:path.join(dir,'打包'),enableCaching:false,gitSource:null,symlinkPublicDir:false,
   webpackOverride:b=>({...b,devtool:false,resolve:{...b.resolve,modules:[mods,'node_modules']}})});
 for(let i=1;i<=Number(process.argv[2]);i++){
   console.log('开始只读解析',i,'后端相同日志级别 error');
   const opt={browserExecutable,serveUrl,inputProps:{配置:c},id:'SeasonDraft',logLevel:'error',timeoutInMilliseconds:35000,
     onBrowserDownload:()=>{throw Error('禁止下载浏览器')}};
   const r=await selectComposition(opt);
   assert.deepEqual([r.id,r.width,r.height,r.fps,r.durationInFrames],['SeasonDraft',1920,1080,24,c.总帧]);
   console.log('合成参数读取成功',i,r.id,r.width,r.height,r.fps,r.durationInFrames);
 }
})().catch(e=>{console.error(String(e.stack).slice(0,1600));process.exitCode=1});
