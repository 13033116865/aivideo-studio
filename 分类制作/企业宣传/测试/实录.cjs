const {根,选项,渲染,核对}=require('../制作/本地工具.cjs');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const dst=核对(path.resolve(process.argv[2])),src=核对(path.join(根,'素材/内部原作/光影海报台.html'));
if(!dst.startsWith(根+'/缓存/')||fs.readdirSync(dst).length)throw Error('只在新的缓存目录摄制');
const 存=(n,b)=>fs.writeFileSync(path.join(dst,n),b,{flag:'wx'});
(async()=>{
 const b=await 渲染.openBrowser('chrome',选项);
 try{
  const p=await b.newPage({context:()=>null,logLevel:'warn',indent:false,pageIndex:0,onBrowserLog:null,onLog:()=>{}});
  await p.setViewport({width:1440,height:810,deviceScaleFactor:1});
  await p.goto({url:pathToFileURL(src).href,timeout:10000});
  const log=[];
  for(let i=0;i<=24;i++){
   const r=await p.evaluate(async (j)=>{
    await document.fonts.ready;
    const el=document.querySelector('#时段');
    el.value=String(j);
    el.dispatchEvent(new Event('input',{bubbles:true}));
    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    const c=id=>document.querySelector(id).toDataURL().split(',')[1];
    return {时刻:document.querySelector('#时刻').innerText,网页:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],图:j%12===0?c('#画布'):null,标:j===0?c('#标识'):null,颜色:[...document.querySelectorAll('i')].map(e=>e.style.background)};
   },i);
   if(r.网页.join(',')!=='1440,810'||!r.时刻)throw Error('排版错误或交互失败 '+r.网页);
   if(r.标)存('标志.png',Buffer.from(r.标,'base64'));
   if(r.图)存('山隐'+i+'.png',Buffer.from(r.图,'base64'));
   const {value:{data}}=await p._client().send('Page.captureScreenshot',{format:'jpeg',quality:94,fromSurface:true});
   存('实录'+i+'.jpg',Buffer.from(data,'base64'));
   const {图,标,...摘要}=r;console.log(i,r.时刻);log.push({样本:i,...摘要});
  }
  if(new Set(log.map(q=>q.时刻)).size!==25)throw Error('时刻重复');
  存('实录记录.json',JSON.stringify(log,null,2));
 }finally{await b.close({silent:true})}
})().catch(e=>{console.error(e);process.exitCode=1})
