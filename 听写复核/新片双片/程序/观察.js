// 在已加载的本机页面运行，无计时器替身，无媒体替身，不操作媒体时间或倍速。
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function check(ok,why){if(!ok)throw Error(why)}
const v=document.querySelector('video'), btns=[...document.querySelectorAll('button[data-file][data-start][data-stop]')];
const record={可见性:[],页面:plan.name,引擎:navigator.userAgent,宽度:innerWidth,按钮数:btns.length,结果:[],通过:false};
const tm=()=>Math.round(1000*v.currentTime);
const frames=()=>v.getVideoPlaybackQuality?.().totalVideoFrames??v.webkitDecodedFrameCount??0;
const path=s=>decodeURIComponent(new URL(s,location.href).pathname);
const until=async(fn,ms=10000)=>{
  let end=performance.now()+ms;
  while(performance.now()<end){
    if(v.error)throw Error('媒体错误 '+v.error.code+' '+v.error.message);
    if(fn())return;
    await wait(20);
  }
  throw Error('等待超时 '+fn.toString().slice(0,120));
};
let events=[],count=0;
try{
  document.addEventListener('visibilitychange',()=>record.可见性.push([Math.round(performance.now()),document.visibilityState]));
  await document.fonts.ready;
  await wait(180);
  record.可见性.push([Math.round(performance.now()),document.visibilityState]);
  check(v&&!v.getAttribute('src')&&v.paused,'播放器应按需加载');
  check(btns.length===plan.rows.length,'镜数或重点段数不同');
  check(document.documentElement.scrollWidth<=innerWidth,'页面溢出');
  for(const [i,b] of btns.entries()){
    let x=plan.rows[i];
    check(new URL(b.dataset.file,location.href).protocol==='file:'&&path(b.dataset.file)===x.file,'原件不符 '+i);
    check(Number(b.dataset.start)===x.start&&Number(b.dataset.stop)===x.stop,'镜界不符 '+i);
  }
  record.链接和时码一致=true;
  record.人工总分=null;
  check(plan.人工总分===null && document.querySelector('#score').textContent==='真人评分未填'&&!document.querySelector('input,textarea,select,form'),'评分边界异常');
  check(document.querySelectorAll('article').length===28,'镜数不符');
  const anchors=[...document.querySelectorAll('a[href^="#"]')];
  check(anchors.length===7&&anchors.every(a=>document.getElementById(decodeURIComponent(a.hash.slice(1)))),'片目导航异常');
  record.页内定位链接=anchors.length;
  document.querySelector('#blind').click();
  check(getComputedStyle(document.querySelector('article div.reveal')).display==='none','未隐藏对照');
  document.querySelector('#blind').click();
  record.只听模式切换=true;
  v.muted=true;
  if(v.requestVideoFrameCallback){
    const seen=()=>{count++;v.requestVideoFrameCallback(seen)};
    v.requestVideoFrameCallback(seen);
  }
  for(const type of ['loadedmetadata','seeking','seeked','playing','pause','ended','error']){
    v.addEventListener(type,()=>events.push({事件:type,毫秒:tm(),时钟:Math.round(performance.now()),累计帧:frames(),回调帧:count}));
  }
  for(const i of plan.order){
    const b=btns[i], row=plan.rows[i];
    record.当前=i+1;
    b.scrollIntoView({block:'center',behavior:'instant'});
    await wait(120);
    const box=b.getBoundingClientRect();
    check(b.contains(document.elementFromPoint(box.left+box.width/2,box.top+box.height/2)),'按钮被遮挡 '+i);
    events=[];
    b.click();
    let extra=null;
    if(plan.legacy){
      await wait(850);
      if(!v.readyState && v.preload==='none' && !v.error && v.paused){
        extra={等待毫秒:850,预载:v.preload,网络状态:v.networkState,就绪:v.readyState,已暂停:v.paused,操作:'另行触发原生播放'};
        await v.play();
      }
    }
    await until(()=>events.some(e=>e.事件==='playing'));
    const first=events.find(e=>e.事件==='playing');
    await until(()=>!v.paused&&tm()>=row.start+180);
    const during=tm(),size=[v.videoWidth,v.videoHeight];
    check(path(v.currentSrc)===row.file && size[0]>0 && size[1]>0 && v.playbackRate===1 && v.muted,'实播原件、画面或倍速异常');
    await until(()=>v.paused&&!v.seeking&&events.some(e=>e.事件==='pause'&&e.时钟>first.时钟));
    await wait(90);
    const settled=tm(),end=events.find(e=>e.事件==='pause'&&e.时钟>first.时钟);
    const seek=events.find(e=>e.事件==='seeked'),n=frames()-first.累计帧,callbacks=count-first.回调帧;
    await wait(360);
    const item={可见:document.visibilityState,额外动作:extra,专题:row.topic,镜:row.num,范围:row.kind,按钮:i+1,期望毫秒:[row.start,row.stop],
      播放首时:first.毫秒,定位毫秒:seek?.毫秒??null,播放中:during,视频尺寸:size,暂停事件毫秒:end.毫秒,停止毫秒:settled,
      再次取样:[v.paused,tm()],自然结束:v.ended,帧增量:n,视频帧回调数:callbacks,事件:events,通过:false};
    record.结果.push(item);
    check(Math.abs(first.毫秒-row.start)<=80&&(row.start===0||seek&&Math.abs(seek.毫秒-row.start)<=80),'起点偏差或没有定位事件');
    check(during<row.stop&&(n>=3||callbacks>=3),'无足够视频帧推进');
    check(Math.abs(end.毫秒-row.stop)<=80&&Math.abs(settled-row.stop)<=80,'镜尾停止偏差');
    check(v.paused&&Math.abs(tm()-settled)<=2,'未保持停止');
    item.通过=true;
    delete record.当前;
  }
  record.网页外链资源数=performance.getEntriesByType('resource').filter(r=>/^(https?|wss?|ftp):/i.test(r.name)).length;
  check(!record.网页外链资源数,'出现外链');
  record.通过=true;
}catch(e){
  record.失败=e.message;record.现场={事件:events,位置:tm(),预载:v.preload,就绪:v.readyState,网络状态:v.networkState,可见:document.visibilityState,状态:document.querySelector('#state')?.textContent||'',已暂停:v.paused,源:v.currentSrc};
}
return JSON.parse(JSON.stringify(record));
