'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const paths={
 menu:'M3 6h18M3 12h18M3 18h18',power:'M12 2v10M6 5a9 9 0 1 0 12 0',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM15 15l6 6',
 plus:'M12 4v16M4 12h16',close:'M5 5l14 14M19 5 5 19',
 pin:'m14 3 7 7-3 1-5 5v5l-5-5-5-5h5l5-5Zm-6 13-6 6',
 lock:'M7 10V7a5 5 0 0 1 10 0v3M5 10h14v11H5zM12 14v3',
 scan:'M3 8V4h5m8 0h5v4M3 16v4h5m8 0h5v-4M7 12l3 3 7-7',
 more:'M5 12h.1M12 12h.1M19 12h.1',play:'M6 4v16l13-8z',pause:'M6 4h4v16H6zM14 4h4v16h-4z',
 next:'M5 5v14l11-7zM19 5v14',prev:'M19 5v14L8 12zM5 5v14',
 volume:'M3 9h4l5-5v16l-5-5H3zm13-1a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14',
 mute:'M3 9h4l5-5v16l-5-5H3zM16 9l6 6m0-6-6 6',
 full:'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
 film:'M3 4h18v16H3zM3 8h18M3 16h18M8 4v4m8-4v4m-8 8v4m8-4v4',
 tick:'M4 12l5 5 11-11',right:'m9 6 6 6-6 6',arrow:'M4 12h16m-6-6 6 6-6 6',
 edit:'m4 16 12-12a3 3 0 0 1 4 4L8 20l-5 1zM13 7l4 4',
 folder:'M3 6V4h7l2 3h9v13H3zM3 10h18',note:'M5 3h14v18H5zM9 8h6m-6 4h6m-6 4h3',
 history:'M3 11a9 9 0 1 1 2 7m-2-8V4m0 6h6m3-3v6l4 2',
 eye:'M2 12Q12-4 22 12 12 28 2 12zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 check:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zM8 12l3 3 5-6'
};
const ic=n=>'<svg aria-hidden="true" class="i '+n+'" viewBox="0 0 24 24"><path d="'+paths[n]+'"/></svg>';
$$('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',ic(el.dataset.icon)));
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const pad=x=>String(x).padStart(2,'0'), clock=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60));
const stamp=t=>{const ticks=Math.round(t*10);return clock(ticks/10)+'.'+ticks%10};
const raw=(label,obj)=>'<details><summary>'+esc(label)+'</summary><pre>'+esc(typeof obj==='string'?obj:JSON.stringify(obj,null,2))+'</pre></details>';
const mark=(k,v)=>'<div class="fact"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>';
const head=(name,right='')=>'<div class="row section"><h2>'+esc(name)+'</h2><small>'+esc(right)+'</small></div>';
const box=(t,kind='')=>'<p class="box '+kind+'">'+esc(t)+'</p>';
const steps=['研究','脚本','分镜','成片对照'],tabs=['分镜','脚本','资料','复核','版本'];
const video=$('video'),dialog=$('#dialog'),content=$('#contents'),bottom=$('#bottom');
let ticket=location.hash.slice(1)||sessionStorage.getItem('studio');
if(location.hash){sessionStorage.setItem('studio',ticket);history.replaceState(null,'','/')}
let sample=false,submitting=false,db,project,film,tab=0,step=0,active=-1,edits,unsavedNotes,alertTimer,down=false,stopped=false,writing=false;
const saved=()=>project.versions.at(-1)?.lines||film.shots.map(s=>[s.line,s.caption]);
const dirty=()=>JSON.stringify(edits)!==JSON.stringify(saved());
const changed=()=>project&&(dirty()||unsavedNotes.some((s,i)=>s!==project.notes[i]));
const version=()=>project.versions.length?'草稿 V'+project.versions.length:'原始脚本';
const media=(id,i=0,k='p')=>'/m/'+ticket+'/'+k+'/'+id+(k==='v'?'':'/'+i);
const date=s=>s.slice(0,16).replace('T',' ');
function toast(s,bad=false){
 const t=$('#notice');clearTimeout(alertTimer);t.textContent=s;t.hidden=false;t.classList.toggle('bad',bad);
 alertTimer=setTimeout(()=>t.hidden=true,bad?6500:3000)
}
function err(s){
 if(dialog.open){$('#error').hidden=false;$('#error').textContent=s}else toast(s,true)
}
function status(ok){
 down=!ok;$('#live').classList.toggle('bad',down);$('#live').textContent=ok?'本机已连接':'已断开';
 $('#connection').hidden=ok;
 if(!ok)$('#connection').textContent='连接已断开，未保存的输入仍在本页。正在重试，请勿刷新。'
}
async function api(path,data){
 if(stopped)throw Error('服务已停止');
 let response;
 try{
  response=await fetch('/api/'+path,{method:data?'POST':'GET',headers:{'X-Studio':ticket||'',...(data?{'Content-Type':'application/json'}:{})},
   body:data?JSON.stringify(data):undefined,cache:'no-store',signal:AbortSignal.timeout(path==='check'?50000:10000)})
 }catch{status(false);throw Error('连接中断，操作结果未确认。恢复后请核对版本。')}
 const ret=await response.json();
 if(!response.ok){if(response.status===403){if(db&&path!=='live')pulse();throw Error(ret.error||'会话已失效。请从启动器打开的新页面进入。')}throw Error(ret.error||'请求失败')}
 if(down)toast('本机连接已恢复，请核对上次操作。');
 status(true);return ret
}
function modal(title,html){
 $('#dialogTitle').textContent=title;$('#form').innerHTML=html;$('#error').hidden=true;
 if(!dialog.open)dialog.showModal()
}
$('#close').onclick=()=>dialog.close();
dialog.onclick=e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)dialog.close()};
function confirmLeave(fn){
 if(!changed()){fn();return}
 modal('有未保存的输入',box('继续将放弃当前项目尚未保存的脚本或复核意见。','warn')+
 '<div class="actions"><button id="cancel">返回编辑</button><button id="discard">放弃并继续</button></div>');
 $('#discard').onclick=()=>{dialog.close();fn()};$('#cancel').onclick=()=>dialog.close()
}
window.onbeforeunload=e=>{if(!stopped&&changed()){e.preventDefault();e.returnValue=true}};
function showLibrary(show){
 $('#library').classList.toggle('open',show);$('#shade').hidden=!show;
}
$('#drawer').onclick=()=>showLibrary(!$('#library').classList.contains('open'));
$('#shade').onclick=()=>showLibrary(false);
document.addEventListener('keydown',e=>{
 if(dialog.open||e.target.matches('input,textarea,select,button,summary'))return;
 if(e.key==='Escape')showLibrary(false);
 if(!project)return;
 if(e.code==='Space'){e.preventDefault();toggle()}
 if(e.key==='ArrowLeft')jump(active-1,false);
 if(e.key==='ArrowRight')jump(active+1,false)
});
function list(){
 const projects=Object.values(db.projects).sort((a,b)=>Number(b.pinned)-Number(a.pinned));
 $('#count').textContent=projects.length;
 const q=$('#search').value.trim().toLowerCase();
 $('#projects').innerHTML=projects.map(p=>{
  const f=db.films[p.film];
  if(![p.name,f.topic,f.key,f.type].join(' ').toLowerCase().includes(q))return '';
  return '<button data-id="'+p.id+'" aria-pressed="'+(project.id===p.id)+'">'+(f.available?'<img src="'+media(f.id)+'" alt="">':ic('lock'))+
   '<span><strong>'+esc(p.name)+'</strong><small>'+(p.pinned?ic('pin'):'')+esc(f.key==='开源解说'?f.key:f.type)+' · '+(p.versions.length?'V'+p.versions.length+' · ':'')+p.approved+'/4</small></span></button>'
 }).join('')||box('没有匹配的项目');
}
$('#search').oninput=list;
$('#projects').onclick=e=>{
 const el=e.target.closest('[data-id]');if(!el||writing)return;
 showLibrary(false);if(project.id!==el.dataset.id)confirmLeave(()=>openProject(el.dataset.id));
};
function overview(){
 list();
 $('#name').textContent=project.name;
 $('#info').textContent=[...(project.name===film.name?[]:['原片《'+film.name+'》']),film.nature,'1080p','24 fps',film.frames+' 帧'].join(' · ').replace(' 帧',' 帧');
 const n=project.approved;
 $('#flow').innerHTML='<div class="row"><h3>本机复核 <small>'+n+'/4</small></h3><button class="quiet" id="goReview">'+(n===4?'查看记录':'复核'+steps[n])+ic('arrow')+'</button></div>'+
 '<div id="steps">'+steps.map((s,i)=>'<button data-step="'+i+'" class="'+(i<n?'done':i===n?'current':'')+'"><i>'+(i<n?ic('tick'):i+1)+'</i>'+s+'</button>').join('')+'</div>';
 $('#goReview').onclick=()=>review(Math.min(n,3));
 $$('[data-step]').forEach(el=>el.onclick=()=>review(+el.dataset.step));
 showSampleBar();
 $('#boundary').innerHTML=ic('lock')+esc((sample?'正在播放审片版。':ready()?'正在播放原片。':project.versions.length?'原片预览，改稿尚未出样。':'原片只读，草稿单独保存。')+'本机复核不产生正式核准或发布。');
}
function openProject(id,preferNew=false){
 sample=false;
 project=db.projects[id];sessionStorage.setItem('lastProject',id);film=db.films[project.film];edits=structuredClone(saved());unsavedNotes=[...project.notes];
 step=Math.min(project.approved,3);tab=0;loadMovie(preferNew&&ready());
}
function loadMovie(isNew){
 sample=isNew&&ready();
 const job=project.trial;
 film=db.films[project.film];
 let prefix='';
 if(sample){
  prefix='/m/'+ticket+'/sample/'+project.id+'/'+job.receipt.任务.slice(2);
  film={...film,frames:job.frames,shots:film.shots.map((s,i)=>({...s,frame:job.timeline[i][0],frames:job.timeline[i][1],line:job.request.lines[i][0],caption:job.request.lines[i][1]}))};
 }
 $('.badge').innerHTML=ic('lock')+(sample?'审片 V'+job.version:'原片');
 const source=sample?'审片版':'原片';
 $('.player').ariaLabel=video.ariaLabel=source+'播放器';
 $('#bigplay').ariaLabel='播放'+source;
 $('#seek').ariaLabel=source+'进度';
 $('#strip').ariaLabel=source+'镜头时间线';
 active=-1;video.pause();video.removeAttribute('src');video.removeAttribute('poster');
 $('#videoFail').hidden=true;$('#bigplay').hidden=!film.available;
 if(film.available){if(!sample)video.poster=media(film.id,0,'cover');video.src=sample?prefix:media(film.id,0,'v')}
 else{$('#videoFail').hidden=false;$('#videoFail span').textContent='凭证过期，已停用播放';$('#retry').hidden=true}
 video.load();video.playbackRate=1;$('#speed').textContent='1×';$('#retry').hidden=!film.available;
 $('#seek').max=film.frames/24;
 $('#strip').innerHTML=film.shots.map((s,i)=>'<button data-jump="'+i+'" aria-label="跳至第 '+(i+1)+' 镜 '+esc(s.title)+'">'+
 (film.available?'<img src="'+(sample?prefix+'/'+i:media(film.id,i))+'" alt="">':'')+'<b>'+pad(i+1)+'</b><time>'+stamp(s.frame/24)+'</time></button>').join('');
 $('#strip').scrollLeft=0;overview();draw();sync(0);$('main').scrollTop=0;
 window.scrollTo(0,0);
}
function selectShot(i){
 if(i===active)return;active=i;
 $$('[data-jump]').forEach(el=>el.setAttribute('aria-current',String(+el.dataset.jump===i)));
 const t=$('#strip [aria-current=true]'),r=$('#strip');
 if(t){const d=t.getBoundingClientRect(),a=r.getBoundingClientRect();if(d.right>a.right||d.left<a.left)r.scrollLeft+=d.left-a.left-20}
 const row=$('.shot[aria-current=true]');
 if(row&&tab===0&&innerWidth>1000){
  const a=row.getBoundingClientRect(),b=content.getBoundingClientRect();
  if(a.top<b.top||a.bottom>b.bottom)content.scrollTop+=a.top-b.top-56
 }
 $('#index').textContent='第 '+pad(i+1)+' / '+pad(film.shots.length)+' 镜';
 $('#prev').disabled=i<=0;$('#next').disabled=i>=film.shots.length-1;
}
function sync(t=video.currentTime){
 if(!film)return;$('#bigplay').hidden=!video.paused||t>0||!film.available;
 const total=film.frames/24;
 $('#time').innerHTML=stamp(Math.min(t,total))+' <span>/ '+stamp(total)+'</span>';
 $('#seek').value=t;$('#progress').value=t/total;
 selectShot(Math.max(0,film.shots.findLastIndex(s=>s.frame<=t*24+.002)))
}
function play(){if(film?.available)video.play().catch(ex=>{if(ex.name!=='AbortError')toast(ex.name==='NotAllowedError'?'浏览器需要手动开始，请点击播放器。':'播放失败，请检查连接和浏览器对 H.264 的支持。',true)})}
function jump(i,auto=true){
 if(!film.available||!film.shots[i])return;
 const t=film.shots[i].frame/24;video.currentTime=t;sync(t);if(auto)play();
}
function toggle(){if(video.paused)play();else video.pause()}
for(const el of [$('#bigplay'),$('#play'),video])el.onclick=toggle;
$('#retry').onclick=()=>{video.load();play()};
$('#prev').onclick=()=>jump(active-1,false);$('#next').onclick=()=>jump(active+1,false);
$('#seek').oninput=e=>{video.currentTime=Number(e.target.value);sync(video.currentTime)};
$('#mute').onclick=()=>{video.muted=!video.muted;$('#mute').innerHTML=ic(video.muted?'mute':'volume');$('#mute').ariaLabel=video.muted?'打开声音':'静音'};
$('#speed').onclick=()=>{const rates=[1,1.25,1.5,2,.75];video.playbackRate=rates[(rates.indexOf(video.playbackRate)+1)%rates.length];$('#speed').textContent=video.playbackRate+'×'};
$('#full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else if($('.player').requestFullscreen)await $('.player').requestFullscreen();else video.webkitEnterFullscreen()}catch{toast('当前浏览器未允许全屏',true)}};
video.onplay=video.onpause=()=>{if(stopped)return;$('#bigplay').hidden=!video.paused||video.currentTime>0||!film?.available;$('#play').innerHTML=ic(video.paused?'play':'pause');$('#play').ariaLabel=video.paused?'播放':'暂停'};
video.ontimeupdate=video.onseeked=()=>sync();
video.onerror=()=>{if(film?.available){$('#videoFail span').textContent=sample?'审片版不可用，请回看原片并核验交付':'暂时无法读取原片';$('#videoFail').hidden=false}};
video.onloadedmetadata=()=>{$('#videoFail').hidden=true};
document.addEventListener('click',e=>{const el=e.target.closest('[data-jump]');if(el){jump(Number(el.dataset.jump));if(innerWidth<=900)$('#screen').scrollIntoView({block:'nearest'})}});

function draw(keep=false){
 const pos=content.scrollTop;
 $('#tabs').innerHTML=tabs.map((name,i)=>'<button data-tab="'+i+'" aria-pressed="'+(i===tab)+'">'+name+(i===1&&dirty()?'*':'')+'</button>').join('');
 bottom.hidden=true;bottom.innerHTML='';
 [shots,script,resources,reviewPanel,historyPanel][tab]();
 if(db.active===project.id)$$('#panel textarea,#save,#accept,#comment,#reset,[data-version]').forEach(el=>el.disabled=true);
 content.scrollTop=keep?pos:0;
 if(tab===0){const last=active;active=-1;selectShot(Math.max(last,0))}
}
function showTab(n){tab=n;draw()}
function review(n){step=n;showTab(3);if(innerWidth<=900)$('#panel').scrollIntoView({block:'start'})}
$('#tabs').onclick=e=>{const el=e.target.closest('button');if(el)showTab(+el.dataset.tab)};
function shots(){
 const qa=sample?project.trial.checks:film.original;
 content.innerHTML='<button id="qaLink">'+ic('check')+(sample?'审片版技术检查 ':'原片质检 ')+Object.values(qa).filter(Boolean).length+'/'+Object.keys(qa).length+'<span>七维待人工</span>'+ic('right')+'</button>'+
 head(sample?'审片版分镜':'原片分镜',film.shots.length+' 镜 · 点击跳播')+
 film.shots.map((s,i)=>'<button class="shot" data-jump="'+i+'"><span class="number">'+pad(i+1)+'</span><span class="shotText">'+
 '<span class="row"><b>'+esc(s.title)+'</b><time>'+stamp(s.frame/24)+'</time></span><span class="caption">'+esc(s.caption)+'</span></span></button>').join('')+
 raw('查看原片分镜记录',film.raw.分镜);
 $('#qaLink').onclick=()=>{showTab(3);const el=$$('.section')[1];if(innerWidth>900)content.scrollTop+=el.getBoundingClientRect().top-content.getBoundingClientRect().top-12;else el.scrollIntoView({block:'center'})}
}
function script(){
 content.innerHTML=head('脚本编辑',version())+
 box('口播与字幕分别另存。修改后，脚本及后续步骤需重新复核。')+
 film.shots.map((s,i)=>'<article class="editor"><button class="quiet" data-jump="'+i+'">'+ic('play')+pad(i+1)+' · '+esc(s.title)+'　'+stamp(s.frame/24)+'</button>'+
 ['口播','字幕'].map((k,j)=>'<label>'+k+'<textarea rows="2" maxlength="450" spellcheck="false" data-i="'+i+'" data-j="'+j+'">'+esc(edits[i][j])+'</textarea></label>').join('')+
 (s.refs.length?'<small>来源 '+esc(s.refs.join('、'))+'</small>':'')+'</article>').join('')+raw('原始脚本',film.raw.脚本);
 bottom.hidden=false;bottom.innerHTML='<button class="quiet" id="reset">撤销编辑</button><button class="primary" id="save">另存为 V'+(project.versions.length+1)+'</button>';
 const update=()=>{$('#save').disabled=$('#reset').disabled=!dirty();$('[data-tab="1"]').textContent=dirty()?'脚本*':'脚本'};
 $$('[data-i]').forEach(el=>el.oninput=()=>{edits[+el.dataset.i][+el.dataset.j]=el.value;update();showSampleBar()});
 $('#reset').onclick=()=>{edits=structuredClone(saved());showSampleBar();draw(true)};
 $('#save').onclick=()=>{
  const empty=$$('[data-i]').find(x=>!x.value.trim());
  if(empty){empty.focus();return err('每一镜的口播和字幕都需要填写。')}
  change('save',edits)
 };
 update()
}
function resources(){
 content.innerHTML=head('研究依据',film.nature)+
 film.research.map(([name,fact,why,where])=>'<article class="source"><h3>'+esc(name)+'</h3><p>'+esc(fact)+'</p><small>'+esc(why)+'</small><code>'+esc(where)+'</code></article>').join('')+
 raw('研究原始记录',film.raw.研究)+head('素材与授权')+box('仅本人本机私用。来源地址以文本展示，工作台不访问外网。')+
 Object.entries(film.materials).map(([k,v])=>v&&typeof v==='object'?raw(k+' · '+Object.keys(v).length+' 项',v):mark(k,v===null?'无':typeof v==='boolean'?(v?'是':'否'):v)).join('')+
 raw('原件相对路径',film.paths)
}
function checkList(label,items){
 return '<details><summary>'+esc(label)+' · '+Object.values(items).filter(Boolean).length+'/'+Object.keys(items).length+'</summary>'+
 Object.entries(items).map(([k,v])=>mark(k,v?'通过':'未通过')).join('')+'</details>'
}
function reviewPanel(){
 const a=project.approved,locked=step>a,done=step<a;
 const tips=['核对来源、使用范围和选题依据。','逐镜对照口播、字幕和研究依据。','对照镜头顺序、关键帧与原片时码。',ready()?'切到审片版重新核对声画。原片复核不能沿用。':'仅记录原片对照。出样后需重新复核。'];
 content.innerHTML=head('本机复核',a+'/4 步通过')+
 '<div class="choices">'+steps.map((s,i)=>'<button data-review="'+i+'" aria-pressed="'+(i===step)+'">'+s+'</button>').join('')+'</div>'+
 box((done?'本步已通过。修改意见会撤销本步及后续审批。':locked?'请先完成「'+steps[a]+'」。':'当前步骤 · '+steps[step])+' '+tips[step],locked||done?'warn':'')+
 '<label>复核意见 · '+esc(version())+'<textarea id="note" maxlength="800" spellcheck="false" rows="3" placeholder="记录核对结果或需要修改的地方">'+esc(unsavedNotes[step])+'</textarea></label>'+
 '<div class="actions"><button id="comment">保存意见</button><button id="accept" class="primary">'+(done?'已本机通过':locked?'前序待审':'本步通过')+'</button></div>'+
 '<p class="muted">仅记录本机方案的复核顺序，不计分、不核准原片。'+(dirty()?'请先保存或撤销脚本编辑。':'')+'</p>'+
 (ready()?head('审片版 V'+project.trial.version,'待本人视听')+checkList('本次试制技术检查',project.trial.checks)+raw('审片版回执',project.trial.receipt):'')+
 head('原片技术记录','技术通过 · 待人工')+checkList('生产质检',film.original)+checkList('正式批复测',film.checks)+
 mark('综合响度',film.stats.综合响度+' LUFS')+mark('真峰',film.stats.真峰+' dB')+
 raw('核查批次及结果路径',film.batch+'\n'+film.paths.结果+'\n'+db.at+' 本片独立核验通过，未重新解码。正式全批启动核查'+(db.full.ok?'通过。':'未通过，未作全批放行。'))+
 head('七维人工评价','待本人视听')+
 '<p class="muted">未评分。下方百分比为既有评价权重。</p>'+
 Object.entries(film.weights).map(([key,v])=>mark(key+' · '+v+'%','待审')).join('');
 $$('[data-review]').forEach(el=>el.onclick=()=>review(+el.dataset.review));
 const note=$('#note');
 const update=()=>{
  unsavedNotes[step]=note.value;
  $('#accept').title=unsavedNotes.some((s,i)=>i!==step&&s!==project.notes[i])?'请先保存其他步骤的意见':'须填写当前复核意见';
  $('#accept').disabled=(ready()&&step===3&&!sample)||locked||done||dirty()||!note.value.trim()||unsavedNotes.some((s,i)=>i!==step&&s!==project.notes[i]);
  $('#comment').disabled=!note.value.trim()||note.value.trim()===project.notes[step]||dirty();
 };
 note.oninput=()=>{update();showSampleBar()};update();
 $('#accept').onclick=()=>change('accept',{step,note:note.value});
 $('#comment').onclick=()=>change('note',{step,note:note.value})
}
function historyPanel(){
 const a=db.learn,b=a.archive,advice=a.advice[film.key];
 const history=[...project.versions].map((v,i)=>[i+1,date(v.at)]).reverse().concat([[0,'随原片保留']]);
 
 content.innerHTML=head('脚本版本',version())+
 history.map(([n,t])=>'<div class="row revision"><div><b>'+(n?'草稿 V'+n:'原始脚本')+'</b><small>'+esc(t)+'</small></div><button data-version="'+n+'">查看</button></div>').join('')+
 head('候选经验','待本人复核')+
 box(advice||'未取得可读建议。','warn')+
 (b?'<p>候选 '+esc(b.version)+' · 复验已封存，未启用。'+esc(b.count)+' 版历史样片中，已知冻结区间定位 '+esc(b.found)+'/'+esc(b.all)+'。仅反映同批回放。</p>'+
 raw('同题历史版本',b.cases.filter(c=>c.专题===film.key))+raw('本轮交接批次','学习迭代/历史批次/'+b.batch+'/报告.json'):box('本轮封存未确认，仍待复核。','warn'))+
 (a.pending.length?box('存在未封存或核验不完整的记录。','warn'):'')+
 raw('学习批次与建议路径',{已核对文件摘要:a.batches,未确认:a.pending,建议:'学习迭代/候选规则/复验建议.json',目录:'学习迭代/历史批次/'})+
 raw('生产复盘原件',film.recap)+head('原片溯源')+
 mark('任务',film.task)+mark('生产版本',film.version)+mark('成片 SHA-256',film.hash)+mark('正式批次',film.batch)+
 head('本机记录',project.events.length+' 条')+[...project.events].reverse().map(v=>'<article class="source"><small>'+esc(date(v.at))+' · '+(v.version?'V'+v.version:'原始脚本')+'</small><p>'+esc(v.action)+'</p><p>'+esc(v.detail)+'</p>'+(v.invalid.length?'<span class="warn">失效 · '+esc(v.invalid.join('、'))+'</span>':'')+'</article>').join('');
 $$('[data-version]').forEach(el=>el.onclick=()=>{
  const n=+el.dataset.version;
  const old=n?project.versions[n-1].lines:db.films[project.film].shots.map(s=>[s.line,s.caption]);
  modal(n?'脚本草稿 V'+n:'原始脚本',old.map(([v,s],i)=>'<article class="source"><b>'+pad(i+1)+' '+esc(film.shots[i].title)+'</b><p>口播　'+esc(v)+'</p><p>字幕　'+esc(s)+'</p></article>').join('')+
    (n===project.versions.length?'':'<button id="restore" class="primary">载入编辑区，暂不保存</button>'));
  if($('#restore'))$('#restore').onclick=()=>{dialog.close();confirmLeave(()=>{edits=structuredClone(old);showSampleBar();showTab(1)})}
 })
}
async function change(op,value){
 if(writing)return;
 if(op==='accept'&&value.step===3&&ready()&&sample)value.task=project.trial.receipt.任务;
 writing=true;const target=project.id;$('#shell').inert=true;
 try{
  const p=await api('change',op==='new'?{op,...value}:{op,id:target,rev:project.rev,value});
  if(!db.films[p.film])return;
  db.projects[p.id]=p;
  dialog.close();
  if(op==='new'){$('#search').value='';showLibrary(false);openProject(p.id)}
  else{
   if(!db.films[p.film]||!project||target!==project.id)return;
   project=p;
   if(op==='save')edits=structuredClone(saved());
   if(['accept','note'].includes(op)){unsavedNotes[value.step]=p.notes[value.step];if(op==='accept')step=Math.min(p.approved,3)}
   if(sample&&!ready())loadMovie(false);else{overview();draw(op==='save')}
  }
  const event=p.events.at(-1);
  toast(event.action+' · 已存本机'+(event.invalid.length?'，已撤销 '+event.invalid.join('、')+' 审批':''))
 }catch(ex){err(ex.message)}finally{writing=false;$('#shell').inert=false}
}
$('#manage').onclick=()=>{
 modal('管理项目','<label>本机项目名<input id="rename" maxlength="36" value="'+esc(project.name)+'"></label>'+
 box('来源 · '+film.name+'。修改项目名不会改变原片或预检主题。')+
 '<div class="actions"><button id="pin">'+ic('pin')+(project.pinned?'取消置顶':'置顶项目')+'</button><button class="primary" id="applyName">保存名称</button></div>');
 $('#applyName').onclick=()=>change('rename',$('#rename').value);
 $('#pin').onclick=()=>change('pin',!project.pinned)
};
function prep(create){
 const fs=Object.values(db.films),types=[...new Set(fs.map(f=>f.type))];
 modal(create?'新建本机方案':'只读预检',
 '<label>制作类型<select id="type">'+types.map(t=>'<option>'+esc(t)+'</option>').join('')+'</select></label>'+
 '<label>已登记主题<select id="topic"></select></label><div id="scope"></div>'+
 (create?'<label>项目名<input id="newName" maxlength="36" autocomplete="off"></label>':'')+
 '<div class="actions"><button id="run" class="primary">'+ic('scan')+'运行预检</button>'+
 (create?'<button id="create">创建方案</button>':'')+'</div><div id="result" aria-live="polite"></div>'+
 raw('历史复测 · 232/232 项通过','统一入口历史记录，不代表本次运行。\n'+film.history));
 const type=$('#type'),topic=$('#topic'),run=$('#run'),result=$('#result');
 function scope(){
  const f=db.films[topic.value];result.innerHTML='';
  $('#scope').innerHTML=box(f.nature+' · '+(f.demo?'自动带 --演练，调用专题输入核验。':'仅核对题目、路由及协议资料摘要。')+'只传固定参数，不读草稿、不渲染。'+(f.key==='画中画'?' 凭证有效至 2027-01-26。':''));
  if(create)$('#newName').value=f.name+' · 方案'
 }
 function setOptions(){
  topic.innerHTML=fs.filter(f=>f.type===type.value).map(f=>'<option value="'+f.id+'">'+esc(f.topic)+'</option>').join('');scope()
 }
 type.value=film.type;setOptions();topic.value=film.id;scope();type.onchange=setOptions;topic.onchange=scope;
 if(create)$('#create').onclick=()=>change('new',{film:topic.value,name:$('#newName').value});
 run.onclick=async()=>{
  type.disabled=topic.disabled=run.disabled=true;
  if(create)$('#create').disabled=true;
  result.textContent='正在调用统一入口…';$('#error').hidden=true;
  try{
   const r=await api('check',{film:topic.value});if(!db.films[topic.value])return;
   result.innerHTML=box((r.ok?'预检通过':'预检阻断')+' · 退出码 '+r.code+' · '+date(r.at),r.ok?'good':'warn')+
    '<pre>'+esc([r.stdout,r.stderr].filter(Boolean).join('\n'))+'</pre>'+raw('本次实际调用参数',r.command)
  }catch(ex){result.textContent=ex.message}
  finally{type.disabled=topic.disabled=run.disabled=false;if(create&&result.isConnected)$('#create').disabled=false}
 }
}
$('#new').onclick=()=>confirmLeave(()=>prep(true));
$('#check').onclick=()=>prep(false);
$('#stop').onclick=()=>{
 modal('停止本机工作台',box('已保存的草稿与意见会保留。'+(changed()?'尚有未保存内容，停止后将丢失。':'关闭后需要重新启动才能访问。'),'warn')+
 '<button id="stopNow">确认停止</button>');
 $('#stopNow').onclick=async()=>{
  try{await api('stop',{stop:true});stopped=true;clearTimeout(expiryTimer);sessionStorage.removeItem('studio');video.pause();video.removeAttribute('src');video.load();film=project=db=edits=unsavedNotes=undefined;dialog.close();document.body.innerHTML='<div class="end"><h1>工作台已停止</h1><p>可以关闭此页。重新打开「启动升级工作台.command」即可继续。</p></div>'}
  catch(ex){err(ex.message)}
 }
};
let heartbeatBusy=false,deadline=Infinity,expiryTimer,lastPulse=0;
function labelSafety(){
 const n=db.blocked.length,flags=$('#isolation'),shield=$('#shield');
 flags.hidden=!n&&db.full.ok;shield.hidden=flags.hidden;
 shield.innerHTML=ic('lock')+(n?n+' 项停用':'全批待核');
 flags.textContent=(db.full.ok?'':'全批核查未通过。')+(n?'已隔离 '+n+' 项，其他项目按单片核验。':'当前仅按单片核验。');
 shield.onclick=()=>modal('原件与权限',box('本次启动的正式全批核查'+(db.full.ok?'通过':'未通过')+'。当前 '+db.allowed.length+' 项单片核验可用。原批次结果未改写。')+
 db.blocked.map(s=>box(s+'，已停止提供该专题内容。','warn')).join('')+
 '<p>重新核权或修复原件后，请停止并重启工作台。</p>')
}
function wipe(){
 if(dialog.open)dialog.close();
 $('#form').replaceChildren();$('#dialogTitle').textContent='';$('#error').textContent='';$('#notice').hidden=true;
}
function restrict(ids,why){
 if(!db)return;
 const drop=db.allowed.filter(i=>ids.includes(i));if(!drop.length)return;
 const current=project&&drop.includes(project.film);
 wipe();
 for(const i of drop){
  const k=db.films[i].key;
  delete db.films[i];delete db.learn.advice[k];
  if(db.learn.archive)db.learn.archive.cases=db.learn.archive.cases.filter(x=>x.专题!==k);
 }
 for(const [i,p] of Object.entries(db.projects))if(drop.includes(p.film))delete db.projects[i];
 db.allowed=db.allowed.filter(i=>!drop.includes(i));
 db.blocked.push(...drop.map(()=>why));labelSafety();
 if(current){
  video.pause();video.removeAttribute('poster');video.removeAttribute('src');video.load();
  $('#strip').replaceChildren();content.replaceChildren();bottom.replaceChildren();$('#flow').replaceChildren();
  $('#sampleBar').replaceChildren();$('#sampleBar').hidden=true;sample=false;project=undefined;film=undefined;edits=[];unsavedNotes=[];active=-1;
  $('#search').value='';sessionStorage.removeItem('lastProject');
  const first=Object.keys(db.projects)[0];
  if(first)openProject(first);else{$('#shell').hidden=true;$('#projects').replaceChildren();$('#name').textContent='';$('#info').textContent=''}
 }else{list();if(tab===4)draw(true)}
 toast(why+'。相关项目已停用。',true)
}
function setLimit(ttl){
 if(!db||!db.films['2fd2f9ba']||ttl==null)return;
 deadline=Math.min(deadline,Date.now()+ttl);
 clearTimeout(expiryTimer);
 expiryTimer=setTimeout(()=>{if(!stopped&&Date.now()>=deadline)restrict(['2fd2f9ba'],'画中画凭证到期')},Math.min(2147000000,Math.max(0,deadline-Date.now())))
}
async function pulse(){
 if(stopped||!ticket||heartbeatBusy)return;
 if(Date.now()>=deadline)restrict(['2fd2f9ba'],'画中画凭证到期');
 heartbeatBusy=true;
 try{
  if(!db){await start();return}
  const r=await api('live');
  if(stopped)return;
  const missing=db.allowed.filter(i=>!r.allowed.includes(i));
  if(missing.length){
   restrict(missing,'单片核验状态变化');
   db.blocked=r.blocked;labelSafety()
  }
  setLimit(r.ttl);lastPulse=Date.now();await watchJob(r)
 }catch{
  if(db&&Date.now()-lastPulse>5000){video.pause();if(db.films['2fd2f9ba'])restrict(['2fd2f9ba'],'暂无法核对时效')}
 }finally{heartbeatBusy=false}
}
async function start(){
 db=await api('state');lastPulse=Date.now();
 $('#env').textContent=db.test?'隔离验证':'';
 labelSafety();setLimit(db.ttl);
 if(!Object.keys(db.projects).length){toast('没有可用项目，点击上方停用提示查看。',true);return}
 $('#shell').hidden=false;
 const prev=sessionStorage.getItem('lastProject');openProject(Object.hasOwn(db.projects,prev)?prev:Object.keys(db.projects)[0])
}
window.addEventListener('pageshow',ev=>{if(ev.persisted)location.reload()});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)pulse()});
start().catch(ex=>err(ex.message));
setInterval(pulse,1600);
function ready(){
 return !!(project&&project.film==='e0c840c6'&&project.trial?.state==='ready'&&project.approved>=3&&project.trial.version===project.versions.length)
}
function showSampleBar(){
 const bar=$('#sampleBar');bar.hidden=project.film!=='e0c840c6';
 const job=project.trial,running=db.active===project.id,ver=project.versions.length;
 $('#panel').classList.toggle('working',running);
 $('#manage').disabled=running;
 if(bar.hidden){bar.replaceChildren();return}
 if(ready()){
  bar.innerHTML='<div><b>'+esc(sample?'审片版 V'+ver:'原片对照')+'</b><small>'+esc(project.approved===4?'已本机复核 · 未正式核准':'新片待复核 · 未评分')+'</small></div><div class="actions"><button id="original" aria-pressed="'+!sample+'">原片</button><button id="sample" aria-pressed="'+sample+'">'+ic('play')+'审片版 V'+ver+'</button></div>';
  $('#original').onclick=()=>{if(sample)loadMovie(false)};
  $('#sample').onclick=()=>{if(!sample)loadMovie(true);play()};
  return
 }
 if(running){
  bar.innerHTML='<div><b>正在本机试制 V'+ver+'</b><small>当前稿已锁定，可继续查看原片。请保留启动终端。</small></div><time id="elapsed"></time>';
  elapsed();return
 }
 const ok=!!ver&&project.approved>=3&&!changed()&&!db.active&&!submitting;
 let reason=!ver?'先修改脚本并另存本机版本。':changed()?'请先保存脚本和意见。':project.approved<3?'还需完成'+steps.slice(project.approved,3).join('、')+'复核。':db.active?'另一份改稿正在本机试制。':'点击即导出并制作，完成后新片重新待审。';
 if(job?.state==='busy')reason='上次处理中断，请复核状态后手动重试。';
 if(job?.state==='failed')reason=job.message;
 bar.innerHTML='<div><b>'+esc(!ver?'四季改稿':job?.state==='failed'?'出样未完成':'改稿 V'+ver)+'</b><small class="'+(job?.state==='failed'?'warn':'')+'">'+esc(reason)+'</small></div><button class="primary" id="produce" '+(ok?'':'disabled')+'>'+ic('film')+'本机出样</button>';
 $('#produce').onclick=produce
}
function elapsed(){
 const el=$('#elapsed');
 if(el&&project?.trial)el.textContent=clock(Math.max(0,(Date.now()-Date.parse(project.trial.start))/1000))
}
setInterval(elapsed,1000);
async function produce(){
 if(writing||submitting||changed()||project.film!=='e0c840c6'||project.approved<3||ready())return;
 submitting=true;writing=true;const id=project.id;$('#shell').inert=true;showSampleBar();
 try{
  const p=await api('trial',{id,rev:project.rev,version:project.versions.length});
  if(!db.films[p.film])return;
  db.projects[id]=p;db.active=id;
  if(project.id===id){project=p;showTab(0)}
 }catch(ex){err(ex.message)}
 finally{writing=false;submitting=false;$('#shell').inert=false;if(project)showSampleBar()}
}
async function watchJob(r){
 if(!project||submitting||writing)return;
 const prior=db.active;db.active=r.active;
 const changedTrials=Object.values(db.projects).filter(p=>p.trial&&r.revisions[p.id]!=null&&r.revisions[p.id]!==p.rev).map(p=>p.id);
 if(prior!==r.active||changedTrials.length){
  let next;try{next=await api('state')}catch(ex){db.active=prior;throw ex}
  for(const id of new Set([prior,r.active,...changedTrials].filter(Boolean))){
   const item=next.projects[id];if(!item||!db.films[item.film])continue;
   db.projects[id]=item;
   if(project.id!==id)continue;
   if(changed()){
    if(sample){project.trial=undefined;loadMovie(false)}
    toast('项目试制状态变化，请先保留未保存输入并刷新。',true);continue
   }
   project=item;unsavedNotes=[...item.notes];step=Math.min(item.approved,3);
   edits=structuredClone(saved());
   if(ready()&&prior===id){
    tab=0;loadMovie(true);toast('审片版已生成，待重新核对内容及声画。');play()
   }else if(sample&&!ready()){loadMovie(false)}else{overview();draw()}
  }
  list();showSampleBar()
 }
}
