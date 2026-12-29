const e=data.films[plan.index],v=document.getElementById('video');
const same=active===plan.index&&decodeURIComponent(location.hash.slice(1))===e.id&&document.getElementById('title').textContent===e.title&&v.src===new URL(e.files.video,location.href).href;
const back=[...document.links].some(a=>a.getAttribute('href')==='../五片人审.html');
return {通过:same&&back&&v.paused,目标:e.id,选中:f.id,标题:document.getElementById('title').textContent,原片:v.src,回到五片:back,未播放:v.paused};
