'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {fileURLToPath}=require('node:url');

module.exports=async function test({root,record,entry,mainId,log,js,send,until,click,snap,viewport,hash,waitMs}){
 record.交互脚本摘要=hash(__filename);
 const info=await js('JSON.parse(document.querySelector("#catalog").textContent)');
 const films=info.films;
 assert.deepEqual(films.map(x=>[x.name,x.frames,x.shots.length,x.checks.length]),[
  ['平均半径',594,6,15],['公转周期',571,6,15],['开源解说',1202,9,18],['数据解析',683,6,18],['四季改稿',1062,10,22]]);
 const receipt=JSON.parse(fs.readFileSync(path.join(root,info.record),'utf8'));
 assert.equal(receipt.文件摘要,record.入口摘要);
 record.收录记录=info.record;record.收录记录摘要=hash(path.join(root,info.record));
 const url=u=>new URL(u,entry).href;
 const okImages='[...document.images].every(x=>x.complete&&x.naturalWidth>0)';
 const panelOk='document.documentElement.scrollWidth<=innerWidth && document.querySelector("#message").hidden';
 let mode;
 const visited=new Set();
 async function link(sel,expected){
  const [href,label,target]=await js('(()=>{const a=document.querySelector('+JSON.stringify(sel)+');return [a.href,a.textContent,a.target]})()');
  const file=fileURLToPath(href);
  assert.equal(target,'_blank');assert.ok(expected.includes(href),'文件目标不符 '+label);
  assert.ok(file.startsWith(path.dirname(root)+'/')&&fs.realpathSync(file)===file);
  if(visited.has(href))return;
  const sha=hash(file);
  await click(sel);
  let id;
  for(let i=0;i<80&&!id;i++){
   const tabs=(await send('Target.getTargets',{},null)).targetInfos;
   const child=tabs.find(t=>t.type==='page'&&t.targetId!==mainId&&t.url===href);
   if(child)id=child.targetId;else await waitMs(45)
  }
  assert.ok(id,'未打开 '+label+' '+path.basename(file));
  try{
   const child=(await send('Target.attachToTarget',{targetId:id,flatten:true},null)).sessionId;
   await send('Network.enable',{},child);await send('Runtime.enable',{},child);
   await send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0},child);
   await until('location.href==='+JSON.stringify(href)+' && document.readyState!=="loading" && document.body','本地文件 '+label,child);
   if(file.endsWith('.mp4')){
    await until('document.querySelector("video")?.videoWidth===1920','打开原片',child);
    await js('document.querySelector("video").pause()',child)
   }else if(file.endsWith('.jpg')){
    await until('document.images[0]?.naturalWidth>0','逐镜图',child)
   }else if(file.endsWith('.json')){
    const raw=await js('document.querySelector("pre")?.textContent||document.body.innerText',child);
    assert.deepEqual(JSON.parse(raw),JSON.parse(fs.readFileSync(file,'utf8')),'JSON 读取不一致 '+label)
   }else if(href===url(info.previous)){
    assert.ok((await js('document.title',child)).includes('本地看片页'))
   }else{
    const [text,shaLine]=await js('[document.querySelector("pre")?.textContent,document.querySelectorAll("p")[1]?.textContent]',child);
    const film=films.find(a=>Object.values(a.views).some(u=>url(u)===href));
    const key=Object.keys(film.views).find(k=>url(film.views[k])===href);
    assert.equal(text,fs.readFileSync(fileURLToPath(url(film.urls[key])),'utf8').replace(/^\uFEFF/,'').replaceAll('\r\n','\n'));
    assert.ok(shaLine.includes(film.hashes[key]));
   }
   assert.equal(hash(file),sha);
   visited.add(href);
   record.关联.push({视口:mode,按钮:label,文件:path.relative(root,file),摘要:sha})
  }finally{
   await send('Target.closeTarget',{targetId:id},null);
   await send('Target.activateTarget',{targetId:mainId},null)
  }
 }
 async function tab(key){
  await click('[data-tab="'+key+'"]');
  await until('document.querySelector(".tabs [aria-pressed=true]")?.dataset.tab==="'+key+'" && '+panelOk+' && '+okImages,'面板 '+key)
 }
 async function pause(){
  if(!await js('v.paused'))await click('#play');
  await until('v.paused&&!v.seeking && document.querySelector("#play").ariaLabel==="播放"','暂停');
  return js('v.currentTime')
 }
 async function go(i){
  const f=films[i];
  await click('.film:nth-child('+(i+1)+')');
  await until('v.currentSrc==='+JSON.stringify(url(f.urls.video))+' && !v.paused && !v.seeking && v.readyState>=2 && v.currentTime>0.28 && v.getVideoPlaybackQuality().totalVideoFrames>=4 && '+panelOk,'播放 '+f.name);
  const t=await js('v.currentTime');await waitMs(320);
  const state=await js('({进度:v.currentTime,已呈现及丢弃帧:v.getVideoPlaybackQuality().totalVideoFrames,丢弃帧:v.getVideoPlaybackQuality().droppedVideoFrames,宽:v.videoWidth,高:v.videoHeight,时长:v.duration,标题:document.querySelector("#title").textContent,声音轨字节:v.webkitAudioDecodedByteCount})');
  assert.equal(state.标题,f.title);assert.equal(state.宽,1920);assert.equal(state.高,1080);
  assert.ok(state.进度>t+0.15 && state.已呈现及丢弃帧-state.丢弃帧>3 && Math.abs(state.时长-f.frames/24)<.045);
  const end=await pause();
  assert.ok(await js('Math.abs(seek.value-v.currentTime)<.32 && document.querySelectorAll(".film[aria-current=true]").length===1'));
  return {视口:mode,影片:f.name,初读:t,...state,暂停:end,跳播:[]}
 }
 async function jump(f,index,which,op){
  const seg=f.shots[index];const sel='.'+which+'[data-index="'+index+'"]';
  await click(sel);
  await until('!v.paused && !v.seeking && v.readyState>=2 && v.currentTime>='+seg.start+' && document.querySelector(\''+sel+'\').getAttribute("aria-current")==="true"','镜头跳播 '+which+index);
  await waitMs(100);
  const pos=await pause();
  assert.ok(pos>=seg.start && pos<Math.min(seg.end,seg.start+1.55),'跳播位置 '+pos+' '+seg.start);
  assert.ok(await js('Math.abs(seek.value-v.currentTime)<.35 && document.querySelector("#player").getBoundingClientRect().top>=-1 && '+panelOk),'跳播后进度或画面');
  op.跳播.push({方式:which==='shot'?'分镜':'字幕',镜:index+1,应起:seg.start,暂停:pos})
 }
 for(const [name,w,h] of [['桌面',1440,1080],['窄屏',390,844]]){
  mode=name;visited.clear();
  if(name==='窄屏'){
   await send('Page.reload',{ignoreCache:true});
   await until('document.querySelectorAll(".film").length===5 && document.querySelector("video").readyState>=1 && document.querySelector("video").paused && '+okImages,'重载');
   assert.equal(await js('v.currentTime'),0)
  }
  await viewport(w,h);await js('window.scrollTo(0,0)');await waitMs(170);
  const f=films[4],op=await go(4);
  assert.ok(op.声音轨字节>0);
  record.操作.push(op);
  await js('window.scrollTo(0,0)');
  await waitMs(140);
  await snap(mode+'五片新稿');
  if(mode==='窄屏'){await viewport(390,1140);await snap('窄屏五片全览');await viewport(390,844)}
  {
   const i=4;
   await tab('shots');assert.equal(await js('document.querySelectorAll(".shot").length'),f.shots.length);
   for(const n of (mode==='桌面'?f.shots.map((_,j)=>j):[1,4,f.shots.length-1]))await jump(f,n,'shot',op);
   await tab('subs');
   assert.deepEqual(await js('[...document.querySelectorAll(".cue")].map(e=>e.lastElementChild.textContent)'),f.shots.map(s=>s.text));
   for(const n of (mode==='桌面'?f.shots.map((_,j)=>j):[0,2,8]))await jump(f,n,'cue',op);
   if(i===4){
    await js('document.querySelector(".tabs").scrollIntoView({block:"center"})');await snap(mode+'字幕跳播');
    await js('window.scrollTo(0,0)');await click('#play');await until('!v.paused && v.currentTime>0.5','播放截图');
    await waitMs(300);await snap(mode+'播放');await pause()
   }
   const expected=[...Object.values(f.urls),...Object.values(f.views),info.record].map(url);
   await link('#original',expected);
   for(const k of ['subs','source','qc']){
    await tab(k);
    if(k==='qc'){
     assert.equal(await js('document.querySelectorAll(".checks span").length'),f.checks.length);
     assert.ok(await js('document.querySelector(".hash").textContent.includes("'+f.hashes.video+'")'));
    }
    if(i===4&&k!=='subs'){await js('window.scrollTo(0,document.body.scrollHeight)');await snap(mode+(k==='qc'?'质检':'来源'))}
    const n=await js('document.querySelectorAll(".links a").length');
    for(let j=1;j<=n;j++)await link('.links a:nth-child('+j+')',expected)
   }
   for(const [key,rel] of Object.entries(f.urls))assert.ok(visited.has(url(f.views[key]||rel)),'漏检 '+key);
   log(mode,f.name,'播放至',op.进度.toFixed(3),'秒，跳播',op.跳播.length,'项，文件核对完成')
  }
  assert.equal(visited.size,9);log(mode,'已打开本地文件',visited.size);
  await tab('shots');
  assert.ok(await js('document.querySelector("#title").textContent.includes("新稿") && document.querySelector("#tech").textContent.includes("人工未审")'));
 }
 log('两种视口全部面板无页面横向溢出')
};
