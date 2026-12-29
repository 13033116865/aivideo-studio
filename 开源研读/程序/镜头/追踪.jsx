import React from 'react';
import {字,层,图,标题,线,进,纸,墨,灰,橙,绿} from './排版';
export function 追踪({m,p,c}){
 const [a,b]=c.路径,k=m.构图;
 if(k==='实截')return <>
  <标题 a={m.标题} b={c.类型==='方图'?'Pillow 12.3.0':'AST  /  PYTHON'} p={p}/>
  <层 x={166} y={309} w={1588} h={468} style={{background:'#204652',boxShadow:'0 22px 55px #031d27'}}>
    <图 name="本机实截" x={14} y={14} w={1560} h={440}/>
    <线 x={14} y={128+202*进(p,.1,.83)} w={8} h={61} color={橙}/>
    <线 x={14} y={452} w={1560*p} color={绿} h={5}/>
  </层>
  <字 x={179} y={804} w={1550} size={35} color={灰}>本机浏览器实截　／　自编脚本的标准输出</字>
 </>;
 if(k==='路径'){
  const xs=[124,720,1316];
  return <>
   <标题 a={m.标题} b="ImageOps.py" p={p}/>
   {['pad','contain','resize'].map((t,i)=>{
     const x=xs[i],g=进(p,i*.22,i*.22+.22),cl=i===0?橙:i===1?绿:纸;
     return <层 key={i} x={x} y={370} w={480} h={330} style={{opacity:.48+g*.52}}>
       <字 x={0} y={0} w={480} size={69} mono color={cl} center>{t}</字>
       <字 x={0} y={114} w={480} size={45} center>{['补成方图','等比计算','执行缩放'][i]}</字>
       {i<2&&<><线 x={430} y={47} w={180*进(p,.08+i*.22,.34+i*.22)} h={5} color={cl}/>
         <字 x={430} y={64} w={180} size={33} center color={cl} mono>{'L'+c.源行[i]}</字>
         <字 x={435+151*进(p,.08+i*.22,.34+i*.22)} y={0} w={66} size={59} color={cl}>›</字></>}
     </层>
    })}
   <层 x={184} y={665} w={1552} h={118} style={{background:'#1b414a'}}>
    <字 x={0} y={27} w={1552} size={44} center color={纸}>{'缩放返回后，pad 调用 paste 贴入画布     ·     L'+c.源行[2]}</字>
    <线 x={0} y={114} w={1552*进(p,.55,.98)} color={绿} h={5}/>
   </层>
  </>;
 }
 if(k==='查找')return <>
  <字 x={119} y={237} w={1670} size={95} color={橙} mono>{m.标题}</字>
  <字 x={119} y={418} w={1680} size={89}>从一个函数，找到下一步</字>
  <字 x={119} y={613} w={1680} size={68} mono color={绿}>{a.函数+'(…) '}</字>
  <线 x={119} y={742} w={1430*p}/>
 </>;
 if(k==='结构'||k==='复查')return <>
  <标题 a={m.标题} b={c.许可} p={p}/>
  {[[c.项目,c.提交],[a.文件.split('/').pop(),'L'+a.定义行],[b.文件.split('/').pop(),'L'+b.行]].map(([file,line],i)=><层 key={i} x={123} y={340+165*i} w={1650} h={142} style={{opacity:.52+.48*进(p,i*.19,i*.19+.28)}}>
   <字 x={0} y={0} w={1200} mono size={Math.min(65,Math.floor(1830/file.length))}>{file}</字>
   <字 x={1220} y={3} w={430} mono size={55} color={i===0?橙:绿} style={{textAlign:'right'}}>{line}</字>
   <线 x={0} y={117} w={1650*进(p,i*.2,i*.2+.44)} color="#628587"/>
  </层>)}
 </>;
 const e=k==='首步'?a:b;
 return <><标题 a={m.标题} b={e.文件.split('/').pop()} p={p}/>
  {[['L'+e.定义行,e.函数+'(…)'],['L'+e.行,e.调用+'(…)']].map(([l,t],i)=>
   <层 key={i} x={143} y={315+i*310} w={1580} h={155} style={{opacity:i===0?1:.48+.52*进(p,.23,.78)}}>
    <字 x={0} y={17} w={325} size={60} color={灰} mono>{l}</字>
    <字 x={348} y={0} w={1270} size={Math.min(88,Math.floor(1960/t.length))} mono color={i===0?纸:绿}>{t}</字>
   </层>)}
  <线 x={493} y={461} w={6} h={126*进(p,.13,.65)} color={橙}/>
  <字 x={546} y={486} w={1080} size={43} color={橙}>调用表达式</字>
 </>;
}
