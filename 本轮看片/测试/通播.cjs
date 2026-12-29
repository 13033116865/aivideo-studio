'use strict';
const assert=require('node:assert/strict');
module.exports=async function play({season,record,entry,click,until,js,log,snap,hash,waitMs}){
 record.通播脚本摘要=hash(__filename);
 const films=await js('JSON.parse(document.querySelector("#catalog").textContent).films');
 assert.deepEqual(films.map(f=>f.frames),[594,571,1202,683,1062]);
 for(const [i,f] of films.entries()){
  if(season && i!==4)continue;
  const start=performance.now();
  const op={影片:f.name,应有帧数:f.frames,成片摘要:f.hashes.video,进度样本:[]};record.操作.push(op);
  await click('.film:nth-child('+(i+1)+')');
  await until('v.currentSrc==='+JSON.stringify(new URL(f.urls.video,entry).href)+' && !v.paused && v.readyState>=2 && v.currentTime>0','起播');
  log('开始',f.name,'1 倍速播放');
  let last=0;
  for(;;){
   const state=await js('({秒:v.currentTime,进度尺:+seek.value,镜头:document.querySelector("#position").textContent,结束:v.ended,倍速:v.playbackRate,媒体错误:!!v.error,提示:document.querySelector("#message").textContent})');
   assert.ok(!state.媒体错误&&!state.提示 && state.倍速===1 && state.秒>=last && state.秒-last<1.8 && Math.abs(state.秒-state.进度尺)<0.65,JSON.stringify(state));
   op.进度样本.push([state.秒,state.进度尺,state.镜头]);last=state.秒;
   if(state.结束)break;
   assert.ok(performance.now()-start<(f.frames/24+16)*1000,'未按期播完');
   await waitMs(490)
  }
  await until('v.paused && document.querySelector("#elapsed").textContent===document.querySelector("#total").textContent && document.querySelector(".film[aria-current=true] .progress").style.width==="100%"','片尾进度');
  Object.assign(op,await js('({末时刻:v.currentTime,容器时长:v.duration,进度条:+seek.value,总计帧:v.getVideoPlaybackQuality().totalVideoFrames,丢帧:v.getVideoPlaybackQuality().droppedVideoFrames,解码音频字节:v.webkitAudioDecodedByteCount,末镜:document.querySelector("#position").textContent,片尾:v.ended})'));
  op.实耗秒=(performance.now()-start)/1000;
  assert.ok(Math.abs(op.末时刻-f.frames/24)<.045 && op.解码音频字节>0 && op.片尾 && op.总计帧>0);
  assert.equal(new Set(op.进度样本.map(p=>p[2])).size,f.shots.length);
  log(f.name,'片尾',op.末时刻,'秒，浏览器计帧',op.总计帧,'丢帧',op.丢帧,'音频解码字节',op.解码音频字节);
 }
 await snap(season?'四季播放至片尾':'五片播放至片尾')
}
