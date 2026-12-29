const $=id=>document.getElementById(id), v=$('video'), {films,spec,statement}=data, R=reviewRules(spec);
const el=(tag,txt,cls='')=>{const e=document.createElement(tag);e.textContent=txt;e.className=cls;return e};
function btn(txt,fn,cls='short'){const b=el('button',txt,cls);b.onclick=fn;return b}
const time=t=>String(Math.floor(t/60000)).padStart(2,'0')+':'+(t%60000/1000).toFixed(3).padStart(6,'0');
const at=()=>Math.min(f.ms,Math.round((v.currentTime||0)*1000));
const msg=t=>$('msg').textContent=t;
let finished=false,mark=null;
let f,d,active=-1,version=0,url='',exportURL='',prefix=0,last=null,wall=0,valid=false,visible=true;
const drafts=films.map(R.fresh),snapshots=[],flags=['seen','heard','fact','signed'];
const fields=spec.map((s,i)=>{
 const row=el('div','','line'),title=el('b',s.name),n=el('input','','num'),why=el('input','','why'),loc=el('select','');
 title.append(el('small',' /'+s.max));n.inputMode='numeric';n.placeholder='—';n.maxLength=2;n.pattern='0|[1-9][0-9]?';
 n.setAttribute('aria-label',s.name+'分数');why.setAttribute('aria-label',s.name+'原因');loc.setAttribute('aria-label',s.name+'定位');
 why.placeholder='评分原因';why.maxLength=600;
 row.append(title,n,why,loc);$('scores').append(row);$('kind').add(new Option(s.name,i));
 row.oninput=()=>{n.setCustomValidity(n.value.trim()&&(!/^(0|[1-9]\d?)$/.test(n.value.trim())||Number(n.value)>s.max)?'分数须为 0 到 '+s.max+' 的整数':'');d.分项[i]={维度:s.name,分数:n.value.trim(),原因:why.value,镜:Number(loc.value)};changed()};
 return {n,why,loc};
});
$('statement').textContent=statement;
function gate(){
 return {verified:!!url&&valid,watched:!!url&&valid&&finished&&prefix>=f.ms,seen:$('seen').checked,heard:$('heard').checked,
   fact:$('fact').checked,signed:$('signed').checked,声明:$('signed').checked?statement:'',连续毫秒:prefix};
}
function closeExport(){
 $('tools').hidden=true;$('json').value='';$('download').removeAttribute('href');
 if(exportURL)URL.revokeObjectURL(exportURL);exportURL='';
}
function changed(){ $('signed').checked=false;closeExport();render() }
function render(){
 const g=gate(),r=R.evaluate(f,d,g);
 for(const k of ['seen','heard'])$(k).disabled=!g.watched;
 $('fact').disabled=!R.real(d.核对依据);
 $('count').textContent=' · '+r.已填+' / 7';
 $('total').textContent=r.总分??'—';$('status').textContent=r.状态;
 $('missing').textContent=r.缺项.length?'待完成 · '+r.缺项.join('、'):'';
 $('result').className=r.缺项.length||r.返工.length?'box warm':'box';
 $('work').replaceChildren();
 for(const a of r.返工){
   const box=el('div','','box');
   box.append(el('h3',a.责任+' · '+a.维度+'　扣 '+a.扣分+' 分'),el('p',a.原因),el('p',a.建议),el('small',a.范围),el('br',''));
   for(const t of a.定位)box.append(btn('镜 '+t.镜+' · '+time(t.起),()=>jump(t.起)));
   for(const n of a.短评)box.append(btn(time(n.毫秒)+' '+n.内容,()=>jump(n.毫秒)));
   $('work').append(box);
 }
}
function notes(){
 $('notes').replaceChildren();
 d.短评.forEach((n,i)=>{
  const row=el('div','','note');
  row.append(btn('镜 '+n.镜+' · '+time(n.毫秒),()=>jump(n.毫秒)),el('span',' '+n.维度+' · '+n.内容+' '),
   btn('撤销',()=>{d.短评.splice(i,1);notes();changed()}));$('notes').append(row);
 });
}
function clock(){
 const t=at(),s=R.shot(f,t);
 $('time').textContent='镜 '+s.n+'　'+time(t);
 $('bar').value=prefix/f.ms;$('coverage').textContent=url?'有声覆盖 '+Math.floor(100*prefix/f.ms)+'%':'预览 · 未核指纹';
 [...$('shots').children].forEach((b,i)=>b.classList.toggle('active',i+1===s.n));
 $('sub').textContent='字幕 · '+s.sub;
 $('asr').textContent=(s.say!==s.sub?'口播稿 · '+s.say+' ｜ ':'')+'机器听写 · '+s.asr+(s.flag?'　建议复听':'');
}
function sample(){
 const now=performance.now(),t=at(),ok=!!url&&valid&&v.currentSrc===url&&!v.seeking&&!v.muted&&v.volume>0&&v.playbackRate===1&&!document.hidden&&visible;
 const old=prefix;
 prefix=R.extend(prefix,last,t,now-wall,ok);
 // 浏览器的音轨尾可能比整帧时长少几毫秒，须收到自然结束且末端相差不足一帧。
 if(ok&&v.ended&&f.ms-prefix<42&&Math.abs(f.ms-t)<42){finished=true;prefix=f.ms;render()}
 last=ok&&!v.paused?t:null;wall=now;
 if(old!==prefix){closeExport();if(prefix>=f.ms)render()}
 clock();
}
function markAt(t){
 mark=t;$('add').textContent=t===null?'＋ 短评':'＋ '+time(t);
}
function reset(){
 valid=false;finished=false;prefix=0;last=null;flags.forEach(k=>$(k).checked=false);
 if(url)URL.revokeObjectURL(url);url='';
 $('verify').textContent='核验定版 · 看听前选择原片';$('finger').open=true;
}
function load(){
 v.pause();reset();v.poster=f.poster;v.src=f.files.video;v.load();clock();render();
}
function show(i){
 version++;markAt(null);v.pause();closeExport();active=i;f=films[i];d=drafts[i];
 [...$('films').children].forEach((b,j)=>b.classList.toggle('active',i===j));
 $('title').textContent=f.title;$('info').textContent='原质检 '+f.qc+'/'+f.qc+' · '+f.shots.length+' 镜';
 $('path').textContent=f.files.video.slice(3);$('hash').textContent='SHA-256 · '+f.sha;
 $('hint').textContent=f.hint;$('sources').replaceChildren();
 for(const [txt,path] of [['研究',f.files.source],['时间轴',f.files.timeline],['质检',f.files.qc],['听写原表',f.asr],['原片位置',f.files.video.slice(0,-6)]]){
   const a=el('a',txt);a.target='_blank';a.rel='noopener noreferrer';a.href=path;$('sources').append(a)
 }
 $('shots').replaceChildren();
 f.shots.forEach(s=>{
   const b=btn(s.n+' · '+time(s.start).slice(3,8),()=>jump(s.start),'');b.title=time(s.start)+' — '+time(s.end)+' '+s.sub;
   const img=el('img','');img.src=s.img;img.alt='';b.prepend(img);$('shots').append(b)
 });
 fields.forEach(({n,why,loc},j)=>{
   const x=d.分项[j];n.setCustomValidity('');n.value=x.分数;why.value=x.原因;loc.replaceChildren(new Option('全片',0));
   f.shots.forEach(s=>loc.add(new Option('镜 '+s.n,s.n)));loc.value=x.镜;
 });
 $('who').value=d.审片人;$('basis').value=d.核对依据;$('comment').value='';$('kind').value='0';
 $('undo').disabled=!snapshots[i];notes();load();
}
function jump(t){
 if(!valid)return msg('请等待原片载入，或选择对应本机文件核验');
 last=null;v.currentTime=t/1000;
 v.play().catch(()=>msg('已定位，请点击视频播放'));
}
films.forEach((film,i)=>{
 const b=btn('',()=>{if(i!==active&&ready()){show(i);msg('保留各片输入，切片后须重新核验、视听与确认。')}},'');
 const img=el('img','');img.src=film.poster;img.alt='';const label=el('span',film.name);
 label.append(el('small',film.shots.length+' 镜 · '+(film.ms/1000).toFixed(1)+' 秒'));b.append(img,label);$('films').append(b)
});
v.onloadedmetadata=()=>{
 valid=v.videoWidth===f.w&&v.videoHeight===f.h&&Math.abs(v.duration*1000-f.ms)<80;
 if(!valid){v.pause();reset();msg('时长或尺寸不符，已阻断。请核验原片。')}
 clock();render();
};
v.onerror=()=>{reset();closeExport();clock();render();msg('媒体无法打开，请选择对应的本机成片')};
v.onplay=()=>{wall=performance.now();last=null;
 if(at()<42&&v.currentSrc===url&&!v.muted&&v.volume>0&&v.playbackRate===1&&visible&&!document.hidden)last=0;
 else sample()
};
v.onseeking=()=>{last=null};v.onseeked=sample;v.onplaying=sample;v.ontimeupdate=sample;v.onpause=sample;v.onended=sample;
for(const e of ['volumechange','ratechange'])v.addEventListener(e,()=>{last=null;sample()});
document.onvisibilitychange=()=>{last=null;if(document.hidden)v.pause();else sample()};
if('IntersectionObserver' in window)new IntersectionObserver(([e])=>{visible=e.intersectionRatio>=0.65;if(!visible){last=null;v.pause()}},{threshold:[0,.65]}).observe(v);
$('resume').onclick=()=>jump(finished?0:Math.max(0,prefix-350));
$('pick').onclick=()=>$('file').click();
async function verify(file){
 if(!file||!ready())return;
 const token=++version;v.pause();closeExport();load();
 try{
  if(file.size!==f.size)throw Error('成片字节数不符');
  if(!window.crypto?.subtle)throw Error('此浏览器缺少本地摘要功能');
  const data=await file.arrayBuffer(),bytes=await crypto.subtle.digest('SHA-256',data);
  if(token!==version)return;
  if([...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('')!==f.sha)throw Error('成片指纹不符');
  valid=false;url=URL.createObjectURL(new Blob([data],{type:'video/mp4'}));v.src=url;v.load();
  $('verify').textContent='已核对 SHA-256 · '+f.sha.slice(0,16);$('finger').open=false;
  v.muted=false;v.playbackRate=1;
  msg('定版一致。请从头有声观看，暂离请先暂停。');
 }catch(e){if(token===version)msg(e.message+'，仍为预览，不能达标。')}
}
$('file').onchange=e=>{verify(e.target.files[0]);e.target.value=''};
document.ondragover=e=>e.preventDefault();document.ondrop=e=>{e.preventDefault();verify(e.dataTransfer.files[0])};
$('who').oninput=e=>{d.审片人=e.target.value;changed()};
$('basis').oninput=e=>{d.核对依据=e.target.value;$('fact').checked=false;changed()};
flags.forEach(k=>$(k).onchange=()=>{if(k!=='signed')$('signed').checked=false;closeExport();render()});
$('comment').onfocus=()=>{if(!$('comment').value&&valid)markAt(at());v.pause()};
$('comment').onblur=()=>{if(!$('comment').value.trim())markAt(null)};
$('add').onclick=()=>{
 const t=$('comment').value.trim();
 if(!t||!valid||d.短评.length>=200)return msg('需已载入视频和非空短评，每片上限 200 条');
 v.pause();d.短评.push(R.entry(f,Number($('kind').value),mark??at(),t));markAt(null);$('comment').value='';notes();changed();
};
$('comment').onkeydown=e=>{if(!e.isComposing&&e.key==='Enter')$('add').click()};
function ready(){if(!$('comment').value.trim())return true;msg('请先添加或清空短评输入');return false}
function persist(fn){if(!ready())return;v.pause();try{fn(R.save(f,d,gate()))}catch(e){msg(e.message)}}
$('store').onclick=()=>persist(raw=>{snapshots[active]=raw;$('undo').disabled=false;msg('已暂存在本页，关闭后丢失。长期保存请导出 JSON。')});
function recover(raw){
 try{
 const restored=R.restore(f,raw);
 if(JSON.stringify(d)!==JSON.stringify(R.fresh())&&!confirm('用所选草稿替换本片输入？当前输入可先导出留存。'))return;
 drafts[active]=restored;show(active);msg('已恢复草稿内容。确认与达标结论已清空，请重新核验和看听。')
 }catch(e){msg('未载入 · '+e.message)}
}
$('undo').onclick=()=>{if(ready())recover(snapshots[active])};
$('import').onclick=()=>{if(ready())$('read').click()};
$('read').onchange=async e=>{
 const file=e.target.files[0],token=version;e.target.value='';if(!file)return;
 if(file.size>512000)return msg('超过草稿文件上限');
 try{const raw=await file.text();if(token===version)recover(raw)}catch{msg('文件不可读')}
};
$('export').onclick=()=>persist(raw=>{
 closeExport();exportURL=URL.createObjectURL(new Blob([raw],{type:'application/json'}));
 const a=$('download');a.href=exportURL;a.download='审片草稿'+f.name+f.sha.slice(0,8)+'迭代'+Date.now()+'.json';a.textContent=a.download;
 a.onclick=e=>{e.preventDefault();$('json').select();msg('已选中文本。按 ⌘C 复制后存为 JSON，或右键上方链接另存为。')};
 $('tools').hidden=false;$('json').value=raw;msg('已生成当前快照，尚未写盘。请另存至本轮人审 / 本地草稿。');
});
$('close').onclick=closeExport;
// 支持本机目录选择的浏览器可以将快照一次写入新文件，不覆盖旧草稿。
if(window.showDirectoryPicker){
 $('disk').hidden=false;
 $('disk').onclick=()=>persist(async raw=>{
   const name='人审草稿'+f.name+f.sha.slice(0,8)+'批次'+Date.now()+'号'+crypto.getRandomValues(new Uint32Array(1))[0]+'.json';
   try{
    const dir=await window.showDirectoryPicker({mode:'readwrite'});
    if(dir.name!=='本地草稿')throw Error('请选择本轮人审下的「本地草稿」');
    try{await dir.getFileHandle(name);throw Error('文件重名，请重新保存')}catch(e){if(e.name!=='NotFoundError')throw e}
    const handle=await dir.getFileHandle(name,{create:true}),out=await handle.createWritable();
    await out.write(raw);await out.close();
    if(await (await handle.getFile()).text()!==raw)throw Error('读回校验失败');
    msg('已写入并读回 '+name);
   }catch(e){msg(e.message+'。也可选择导出 JSON。')}
 });
}
show(0);
