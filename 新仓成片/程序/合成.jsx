import React,{useLayoutEffect,useRef} from 'react';
import {registerRoot,AbsoluteFill,Sequence,Composition,useCurrentFrame} from 'remotion';

import {讲解} from './镜头/讲解';
import {字,层,线,纸,墨,灰,绿,橙} from './镜头/排版';
function 场景({m,c}){
 const f=useCurrentFrame(),p=f/Math.max(1,m.帧数-1),ref=useRef(null);
 const label=m.构图==='实截'?'本机静态检查 · 实截':(['分流','顺序','分段'].includes(m.构图)?'源码分支 · 静态推导':'教学示意 · 中文释义');
 useLayoutEffect(()=>{
   const els=[...ref.current.querySelectorAll('[data-text]')];
   const box=ref.current;
   const rows=els.map(el=>{
    let left=0,top=0;
    for(let n=el;n&&n!==box;n=n.offsetParent){left+=n.offsetLeft;top+=n.offsetTop}
    const ok=el.scrollWidth<=el.clientWidth+1&&left>=50&&top>=35&&left+el.offsetWidth<=1870&&top+el.offsetHeight<=1035;
    if(!ok)throw Error('排版越界 '+el.innerText+' '+[left,top,el.scrollWidth,el.offsetWidth]);
    return [el.innerText,left,top,el.scrollWidth,el.offsetHeight];
   });
   console.log('BOX|'+JSON.stringify({镜:m.序,帧:f,框:rows}));
 },[f,m]);
 return <AbsoluteFill ref={ref} style={{color:纸,background:'radial-gradient(ellipse at 72% 31%,#1b354e,#0a1729 69%)',fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif'}}>
   <线 x={115} y={62} w={18} h={29} color={橙}/>
   <字 x={158} y={54} w={1132} size={31} color={灰} weight={500} style={{letterSpacing:1}}>{'读源码    /    '+c.项目+'    @ '+c.提交}</字>
   <字 x={1260} y={54} w={543} size={31} color={灰} weight={500} style={{textAlign:'right'}}>{label+'     '+String(m.序+1).padStart(2,'0')+' / '+String(c.镜头.length).padStart(2,'0')}</字>
   <AbsoluteFill style={{transformOrigin:'960px 495px',transform:'scale('+(.982+.034*p)+')'}}>
   {<讲解 m={m} p={p} c={c}/>}
   </AbsoluteFill>
   <层 x={0} y={896} w={1920} h={184} style={{background:'#081322'}}/>
   <字 x={104} y={929} w={1712} size={54} color={纸} center weight={550}>{m.字幕.text}</字>
   <线 x={112} y={1035} w={1696} h={5} color="#32505b"/>
   <线 x={112} y={1035} w={1696*(m.首帧+f+1)/c.总帧} h={5} color={橙}/>
   {c.镜头.slice(1).map(s=><线 key={s.序} x={112+1696*s.首帧/c.总帧} y={1034} w={7} h={7} color="#081322"/>)}
 </AbsoluteFill>;
}
const 影片=({配置:c})=><AbsoluteFill>{c.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数}><场景 m={m} c={c}/></Sequence>)}</AbsoluteFill>;
const 根=()=><Composition id="Study" component={影片} width={1920} height={1080} fps={24} durationInFrames={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(根);
