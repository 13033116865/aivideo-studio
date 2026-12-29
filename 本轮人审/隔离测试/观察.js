const find=id=>document.getElementById(id),media=find('video'),items=[];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function wait(fn,what){for(let j=0;j<120;j++){if(fn())return;await sleep(25)}throw Error(what+' '+find('msg').textContent)}
try{
 for(let i=0;i<5;i++){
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
   const ok=Math.abs(stamp-request*1000)<15&&Math.abs(request-end)<.08&&Math.abs(pos-start)<80&&src.endsWith(data.films[i].files.video.slice(2))&&find('total').textContent==='—'&&find('seen').disabled&&media.paused&&Math.abs(media.currentTime-end)<.005&&find('status').textContent==='技术通过待人工'&&shots.length===data.films[i].shots.length;
   items.push({片名:find('title').textContent,来源:src,镜数:shots.length,定位毫秒:pos,目标毫秒:start,短评锁定毫秒:stamp,呈现帧时刻:presented,请求暂停秒:request,暂停秒:end,复采秒:media.currentTime,总分:find('total').textContent,实看禁用:find('seen').disabled,状态:find('status').textContent,增加帧:frame()-before,事件:events,通过:ok});
 }
 find('export').click();
 const obj=JSON.parse(find('json').value),empty=obj.本次评估.总分===null&&!obj.本次确认.watched&&obj.草稿.分项.every(s=>s.分数==='');

 const copy=new File([find('json').value],'空白草稿.json',{type:'application/json'});
 const transfer=new DataTransfer();transfer.items.add(copy);find('read').files=transfer.files;
 await find('read').onchange({target:find('read')});
 const reload=find('msg').textContent.includes('已恢复')&&find('total').textContent==='—';
 const external=performance.getEntriesByType('resource').filter(e=>/^https?:/i.test(e.name)).length;
 return {通过:items.every(t=>t.通过)&&reload&&empty&&!external,空表文件回读:reload,空表导出:empty,外链资源:external,静音:true,人工评分:null,结果:items,溢出:document.documentElement.scrollWidth>innerWidth};
}catch(e){media.pause();return {通过:false,失败:String(e),结果:items}}
