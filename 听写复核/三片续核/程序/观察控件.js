const delay=ms=>new Promise(r=>setTimeout(r,ms)),v=document.querySelector('video');
const by=id=>document.getElementById(id),choose=n=>document.querySelector('button[data-start="'+n+'"]');
const tm=()=>Math.round(v.currentTime*1000);
const check=(ok,msg)=>{if(!ok)throw Error(msg)};
const until=async fn=>{
 const t=performance.now();
 while(!fn()){if(performance.now()-t>6500)throw Error('等待超时 '+fn.toString());await delay(20)}
};
const report={通过:false,页面:location.pathname,原速:true,静音:true,事件:[]};
v.muted=true;
for(const type of ['playing','pause','seeked','error'])v.addEventListener(type,()=>report.事件.push([type,tm()]));
try{
  by('blind').click();
  const card=document.querySelector('#row4 .reveal');
  check(!v.controls&&getComputedStyle(card).display==='none'&&getComputedStyle(by('cover')).display==='grid','未遮挡');
  report.隐藏对照=true;
  choose(13417).click();
  await until(()=>!v.paused&&tm()>13850);
  by('pause').click();
  await until(()=>v.paused);
  const one=tm();await delay(400);
  report.手动暂停=[one,tm()];check(Math.abs(one-tm())<=2,'手动暂停未保持');
  by('pause').click();await until(()=>!v.paused&&tm()>one+210);
  report.恢复位置=tm();
  by('repeat').click();await until(()=>!v.paused&&tm()<one&&tm()>=13417);
  report.重播位置=tm();
  by('blind').click();
  check(v.controls&&getComputedStyle(card).display!=='none'&&getComputedStyle(by('cover')).display==='none','对照未恢复');
  report.恢复对照=true;
  choose(39310).click();await until(()=>!v.paused&&tm()>39510);
  choose(19400).click();await until(()=>!v.paused&&tm()>19500&&tm()<21000);
  check(decodeURIComponent(v.currentSrc).endsWith('制作202612270136226bea8572/成片.mp4'),'换片来源有误');
  report.切换中=tm();
  await until(()=>v.paused&&!v.seeking);
  report.停点=tm();await delay(400);
  check(Math.abs(report.停点-21150)<=80 && v.paused&&Math.abs(tm()-report.停点)<=2,'切换后停点异常');
  check(v.playbackRate===1 && v.muted,'原速或静音状态有误');
  report.通过=true;
}catch(err){report.失败=err.message}
return report;
