import React,{useLayoutEffect,useRef} from 'react';
import {registerRoot,AbsoluteFill,Sequence,Composition,useCurrentFrame} from 'remotion';
import {海湾} from './镜头/海湾';
import {追踪} from './镜头/追踪';
import {字,层,线,纸,墨,灰,绿,橙} from './镜头/排版';
function 场景({m,c}){
 const f=useCurrentFrame(),p=f/Math.max(1,m.帧数-1),ref=useRef(null);
 const square=c.类型==='方图',tech=['路径','查找','结构','首步','次步','复查'].includes(m.构图);
 const label=m.构图==='实截'?'运行输出页实截':tech?'固定提交 · 静态解析':m.构图==='代码'||m.构图==='选择'?'本机实验结果':'自绘图 · 几何示意';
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
 return <AbsoluteFill ref={ref} style={{color:纸,background:'radial-gradient(ellipse at 72% 31%,#173f48,#0b222e 69%)',fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif'}}>
   <线 x={115} y={62} w={18} h={29} color={橙}/>
   <字 x={158} y={54} w={1132} size={31} color={灰} weight={500} style={{letterSpacing:1}}>{'开源研读    /    '+c.项目+'    @ '+c.提交}</字>
   <字 x={1260} y={54} w={543} size={31} color={灰} weight={500} style={{textAlign:'right'}}>{label+'     '+String(m.序+1).padStart(2,'0')+' / '+String(c.镜头.length).padStart(2,'0')}</字>
   <AbsoluteFill style={{transformOrigin:'960px 495px',transform:'scale('+(.952+.074*p)+')'}}>
   {square&&!tech&&m.构图!=='实截'?<海湾 m={m} p={p} c={c}/>:<追踪 m={m} p={p} c={c}/>}
   </AbsoluteFill>
   <层 x={0} y={896} w={1920} h={184} style={{background:'#091c28'}}/>
   <字 x={104} y={929} w={1712} size={54} color={纸} center weight={550}>{m.字幕.text}</字>
   <线 x={112} y={1035} w={1696} h={5} color="#32505b"/>
   <线 x={112} y={1035} w={1696*(m.首帧+f+1)/c.总帧} h={5} color={橙}/>
   {c.镜头.slice(1).map(s=><线 key={s.序} x={112+1696*s.首帧/c.总帧} y={1034} w={7} h={7} color="#091c28"/>)}
 </AbsoluteFill>;
}
const 影片=({配置:c})=><AbsoluteFill>{c.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数}><场景 m={m} c={c}/></Sequence>)}</AbsoluteFill>;
const 根=()=><Composition id="Study" component={影片} width={1920} height={1080} fps={24} durationInFrames={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(根);
