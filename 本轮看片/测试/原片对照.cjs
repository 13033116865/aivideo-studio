'use strict';
const assert=require('node:assert/strict'),{fileURLToPath}=require('node:url');
module.exports=async function control({record,entry,until,js,log,send,snap,hash,waitMs}){
 record.对照脚本摘要=hash(__filename);
 const f=await js('JSON.parse(document.querySelector("#catalog").textContent).films[0]');
 const file=new URL(f.urls.video,entry);
 assert.equal(file.protocol,'file:');assert.equal(f.frames,594);
 assert.equal(hash(fileURLToPath(file)),f.hashes.video);
 const start=performance.now();
 const nav=await send('Page.navigate',{url:file.href});assert.ok(!nav.errorText);
 await until('document.querySelector("video")?.videoWidth===1920','浏览器内置播放器');
 await js('document.querySelector("video").play()');
 log('直接打开原片',f.name);
 const op={影片:f.name,成片摘要:f.hashes.video,进度样本:[]};record.操作.push(op);
 for(;;){
  const state=await js('(()=>{const m=document.querySelector("video"),q=m.getVideoPlaybackQuality();return {末时刻:m.currentTime,容器时长:m.duration,总计帧:q.totalVideoFrames,丢帧:q.droppedVideoFrames,解码音频字节:m.webkitAudioDecodedByteCount,片尾:m.ended,倍率:m.playbackRate,页面可见:document.visibilityState}})()');
  op.进度样本.push([state.末时刻,state.总计帧,state.丢帧]);
  assert.equal(state.倍率,1);
  if(state.片尾){Object.assign(op,state);break}
  assert.ok(performance.now()-start<43000,'内置播放器超时');
  await waitMs(490)
 }
 op.实耗秒=(performance.now()-start)/1000;
 assert.ok(Math.abs(op.末时刻-f.frames/24)<.045 && op.解码音频字节>0 && op.片尾);
 log(f.name,'原片直开末时刻',op.末时刻,'秒，浏览器计帧',op.总计帧,'丢帧',op.丢帧);
 await snap('原片直开至片尾')
}
