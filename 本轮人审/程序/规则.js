'use strict';
function reviewRules(spec){
 const text=(v,n=600)=>typeof v==='string' && v.length<=n && !/[\p{C}\p{Zl}\p{Zp}]/u.test(v);
 const real=v=>text(v)&&/[\p{L}\p{N}]/u.test(v)&&!/^(无|待填|略|未知|待定|未审|未填写|无意见|N\/A|null|未核|待核|未核实)$/i.test(v.trim());
 const score=(v,i)=>typeof v==='string'&&/^(0|[1-9]\d?)$/.test(v)&&Number(v)<=spec[i].max;
 const fresh=()=>({审片人:'',核对依据:'',分项:spec.map(s=>({维度:s.name,分数:'',原因:'',镜:0})),短评:[]});
 const bind=f=>({类型:f.domain,任务:f.id,成片摘要:f.sha,交付摘要:f.delivery});
 const shot=(f,at)=>f.shots.find(s=>at<s.end)||f.shots.at(-1);
 const entry=(f,i,t,msg)=>({维度:spec[i].name,镜:shot(f,t).n,毫秒:t,内容:msg});
 function check(f,d){
   const exact=(o,ks)=>o&&Object.keys(o).sort().join('|')===ks.sort().join('|');
   if(!exact(d,Object.keys(fresh()))||!text(d.审片人,60)||!text(d.核对依据)||
     !Array.isArray(d.分项)||d.分项.length!==7||!d.分项.every((s,i)=>exact(s,['维度','分数','原因','镜'])&&s.维度===spec[i].name&&
       (s.分数===''||score(s.分数,i))&&text(s.原因)&&Number.isInteger(s.镜)&&s.镜>=0&&s.镜<=f.shots.length)||
     !Array.isArray(d.短评)||d.短评.length>200||!d.短评.every(n=>exact(n,['维度','镜','毫秒','内容'])&&spec.some(s=>s.name===n.维度)&&
       Number.isInteger(n.毫秒)&&n.毫秒>=0&&n.毫秒<=f.ms&&shot(f,n.毫秒).n===n.镜&&text(n.内容,180)&&n.内容.trim()))
       throw Error('草稿内容无效，请核对整数分值、维度、短评及镜头时码');
 }
 function restore(f,raw){
   if(typeof raw!=='string'||raw.length>512000)throw Error('草稿过大');
   const o=JSON.parse(raw);
   for(const [k,v] of Object.entries(bind(f)))if(o?.[k]!==v)throw Error('草稿类型、任务或指纹不符，请先选对定版');
   check(f,o.草稿);
   return o.草稿; // 不接收任何既有结论、确认、播放进度
 }
 function evaluate(f,d,g){
   const need=[],work=[];
   const complete=d.分项.map((s,i)=>score(s.分数,i)&&real(s.原因));
   const total=complete.every(Boolean)?d.分项.reduce((sum,s)=>sum+Number(s.分数),0):null;
   if(!f.qc)need.push('技术质检');
   if(!g.verified)need.push('核验原片');
   if(!g.watched)need.push('全片有声播放');
   if(!g.seen||!g.heard)need.push('本人看听确认');
   if(!real(d.核对依据)||!g.fact)need.push('事实核对与依据');
   if(!real(d.审片人)||!g.signed)need.push('署名与独立声明');
   if(total===null)need.push('七项分数及原因');
   if(total!==null&&total<85){
     d.分项.forEach((s,i)=>{
       const rule=spec[i],lost=rule.max-Number(s.分数);
       if(!lost)return;
       const notes=d.短评.filter(n=>n.维度===s.维度);
       const loc=s.镜?[s.镜]:notes.length?[]:f.shots.map(x=>x.n);
       for(const n of notes)if(!loc.includes(n.镜))loc.push(n.镜);
       const ranges=loc.map(k=>{const t=f.shots[k-1];return {镜:k,起:t.start,止:t.end}});
       work.push({维度:s.维度,扣分:lost,原因:s.原因,责任:rule.role,建议:rule.action,范围:!s.镜&&!notes.length?'全片逐镜排查，尚未指定问题镜':'指定镜头',定位:ranges,短评:notes});
     });
     work.sort((a,b)=>b.扣分-a.扣分);
   }
   return {总分:total,已填:complete.filter(Boolean).length,缺项:need,状态:work.length?'低于 85 · 退回，需后续制作处理':need.length?'技术通过待人工':'草稿达标 · 非正式审核',返工:work};
 }
 function save(f,d,g){
   check(f,d);
   return JSON.stringify({...bind(f),保存时间:new Date().toISOString(),草稿:d,本次确认:g,本次评估:evaluate(f,d,g),正式入库:false,自动发布:false},null,2);
 }
 function extend(ms,last,at,elapsed,valid){
   if(!valid||last===null||last>ms+2||at<last||at-last>elapsed+100||elapsed>1500)return ms;
   return Math.max(ms,at);
 }
 return {fresh,restore,save,evaluate,entry,shot,extend,real};
}
if(typeof module!=='undefined')module.exports=reviewRules;
