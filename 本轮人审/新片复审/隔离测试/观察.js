const find=id=>document.getElementById(id),media=find('video'),items=[];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function wait(fn,what){for(let j=0;j<120;j++){if(fn())return;await sleep(25)}throw Error(what+' '+find('msg').textContent)}
try{
 for(let i=0;i<data.films.length;i++){
   find('films').children[i].click();
   media.muted=true;
   await wait(()=>media.readyState>=1&&media.videoWidth===1920,'载入');
   const shots=find('shots').children,src=decodeURI(media.currentSrc),start=data.films[i].shots[1].start;
   let events=[],pos=null;
   media.addEventListener('seeked',()=>{pos=media.currentTime*1000;events.push('定位')},{once:true});
   media.addEventListener('playing',()=>events.push('播放'),{once:true});
   const frame=()=>media.getVideoPlaybackQuality().totalVideoFrames;
   const before=frame();let presented=[],callback;
   function record(_,meta){
    if(media.paused||decodeURI(media.currentSrc)!==src)return;
    if(meta.mediaTime*1000>=start-45)presented.push(meta.mediaTime);
    if(!media.paused)callback=media.requestVideoFrameCallback(record);
   }
   shots[1].click();callback=media.requestVideoFrameCallback(record);
   await wait(()=>events.length>=2&&media.currentTime*1000>start+300&&frame()>before&&presented.length>1&&presented.at(-1)>presented[0],'播放');
   media.cancelVideoFrameCallback(callback);
   const request=media.currentTime;
   let pauseEvent=false;media.addEventListener('pause',()=>pauseEvent=true,{once:true});find('comment').focus();
   const stamp=mark;find('comment').blur();
   await wait(()=>pauseEvent,'暂停事件');await sleep(80);const end=media.currentTime;await sleep(150);
   const pausedAt=media.currentTime;
   const ok=Math.abs(stamp-request*1000)<15&&Math.abs(request-end)<.08&&Math.abs(pos-start)<80&&src===decodeURI(new URL(data.films[i].files.video,location.href).href)&&find('total').textContent==='—'&&find('seen').disabled&&media.paused&&Math.abs(media.currentTime-end)<.005&&find('status').textContent==='技术通过待人工'&&shots.length===data.films[i].shots.length;

 const film=data.films[i];
 const asr=(film.files.asr?find('asr').textContent.includes('机器听写'):find('asr').textContent.includes('未找到匹配的听写记录'));
 find('export').click();
 const obj=JSON.parse(find('json').value),empty=obj.本次评估.总分===null&&!obj.本次确认.watched&&obj.草稿.分项.every(s=>s.分数==='');

 const copy=new File([find('json').value],'空白草稿.json',{type:'application/json'});
 const transfer=new DataTransfer();transfer.items.add(copy);find('read').files=transfer.files;
 await find('read').onchange({target:find('read')});
 const reload=find('msg').textContent.includes('已恢复')&&find('total').textContent==='—';

 const identity=obj.任务===film.id&&obj.成片摘要===film.sha&&obj.交付摘要===film.delivery&&obj.技术报告摘要===film.hashes.qc&&obj.时间轴摘要===film.hashes.timeline;
 let reject=0;
 for(const key of ['类型','任务','成片摘要','交付摘要','技术报告摘要','时间轴摘要','字幕摘要']){
   try{R.restore(film,JSON.stringify({...obj,[key]:'错配演练'}))}catch{reject++}
 }
 items.push({片名:film.title,来源:src,镜数:shots.length,目标毫秒:start,定位毫秒:pos,短评锁定毫秒:stamp,请求暂停秒:request,暂停秒:end,复采秒:pausedAt,呈现帧时刻:presented,事件:events,空表导出:empty,空表文件回读:reload,错配拦截:reject,听写提示正确:asr,身份一致:identity,通过:ok&&identity&&asr&&reject===7&&empty&&reload});
 }
 const external=performance.getEntriesByType('resource').filter(e=>/^https?:/i.test(e.name)).length;
 return {通过:items.length>0&&items.every(t=>t.通过)&&!external,外链资源:external,静音:true,人工评分:null,结果:items,溢出:document.documentElement.scrollWidth>innerWidth};
}catch(e){media.pause();return {通过:false,失败:String(e),结果:items}}
