'use strict';
const v=document.querySelector("video"), state=document.querySelector("#state");
let current=null, serial=0, stop=0, ready=false, finished=false, frame=0, timer=0;
function clear(){cancelAnimationFrame(frame);clearTimeout(timer)}
function say(t){state.textContent=(current?.textContent||"")+"　"+t}
function permitted(b){
 const today=new Intl.DateTimeFormat("sv-SE",{timeZone:"Asia/Shanghai"}).format(new Date());
 return !b.dataset.to || (today>=b.dataset.from && today<=b.dataset.to);
}
function limit(){
 if(!ready || !current || finished)return;
 if(v.ended || v.currentTime>=stop){
   finished=true; clear(); v.pause(); say("停在 "+v.currentTime.toFixed(3)+" 秒");
 }
}
function watch(){
 clear();
 if(!ready||v.paused||finished)return;
 limit();
 if(!finished){
   frame=requestAnimationFrame(watch);
   timer=setTimeout(limit,Math.max(5,(stop-v.currentTime)*1000/v.playbackRate));
 }
}
function start(b){
 const id=++serial;clear();ready=false;finished=false;v.pause();
 v.onloadedmetadata=null;
 current?.closest("section").classList.remove("active");
 current?.removeAttribute("aria-pressed");
 current=b;
 if(!permitted(b)){v.removeAttribute("src");v.load();say("演练日期不符，已停止。");return}
 b.closest("section").classList.add("active");b.setAttribute("aria-pressed","true");
 const begin=Number(b.dataset.start)/1000;
 stop=Number(b.dataset.stop)/1000;
 say("定位中");
 const seek=()=>{
   if(serial!==id)return;
   v.currentTime=begin;ready=true;
   if(!v.paused)watch();
 };
 const error=()=>{if(id===serial)say("播放受限，请核对原件或使用本机播放器。")};
 v.onerror=error;
 if(v.getAttribute("src")===b.dataset.file && v.readyState>=1)seek();
 else{v.preload="auto";v.onloadedmetadata=seek;v.src=b.dataset.file;v.load()}
 v.play().then(()=>{if(serial===id&&!finished){say("播放中");watch()}}).catch(error);
}
for(const b of document.querySelectorAll("button[data-file]")) b.onclick=()=>start(b);
v.addEventListener("play",()=>{if(current&&(finished||!permitted(current)))start(current)});
v.addEventListener("playing",()=>{if(ready&&!finished){say("播放中");watch()}});
v.addEventListener("pause",()=>{if(v.paused&&ready&&!finished){clear();say("已暂停")}});
v.addEventListener("timeupdate",limit);
v.addEventListener("ended",limit);
