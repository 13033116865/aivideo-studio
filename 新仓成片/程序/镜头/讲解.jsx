import React from 'react';
import {字,图,线,层,进,纸,橙,绿,灰,墨,单} from './排版';
const 金='#ffca72',蓝='#a0bbda',暗='#0c1b2b';
const 行=({x,y,w=1600,t,size=66,color=纸,mono=false,center=false,style={}})=><字 {...{x,y,w,size,color,mono,center,style}}>{t}</字>;
const 题=({t,tag})=><><行 x={122} y={142} size={74} t={t}/><行 x={1230} y={166} w={566} t={tag} color={绿} size={42} mono style={{textAlign:'right'}}/></>;
function 钟({p,x,y,s}){
 const r=219,theta=(p*1.2+.36)*Math.PI*2;
 return <层 x={x} y={y} w={s} h={s}><svg width={s} height={s} viewBox="0 0 520 520">
  <circle cx="260" cy="260" r="250" stroke="#526889" fill="#0e2139" strokeWidth="2"/>
  {Array.from({length:60},(_,i)=><line key={i} x1="260" x2="260" y1="29" y2={i%5===0?56:42} strokeWidth={i%5===0?5:2} stroke={i%5===0?纸:'#7391ad'} transform={'rotate('+6*i+' 260 260)'}/>)}
  <circle cx="260" cy="260" r={r-34} fill="none" stroke={绿} strokeWidth="12" strokeDasharray={(r-34)*Math.PI*2*(.1+.86*p)+' 1500'} transform="rotate(-90 260 260)" strokeLinecap="round"/>
  <g strokeLinecap="round"><line x1="260" x2="260" y1="260" y2="142" stroke={纸} strokeWidth="14" transform="rotate(296 260 260)"/>
  <line x1="260" x2={260+Math.cos(theta)*154} y1="260" y2={260+Math.sin(theta)*154} stroke={金} strokeWidth="9"/></g>
  <circle cx="260" cy="260" r="15" fill={金}/><circle cx="260" cy="260" r="6" fill={暗}/>
 </svg></层>
}
function 流({p,x,y,w,color=绿}){
 return <><线 x={x} y={y} w={w} h={4} color="#38516c"/><线 x={x} y={y} w={w*p} h={5} color={color}/><层 x={x+w*p-8} y={y-6} w={17} h={17} style={{borderRadius:27,background:color}}/></>;
}
function 叉({p}){
 return <svg width="1920" height="870" style={{position:'absolute',left:0,top:0}}>
 {[0,1].map(i=>{
  const y=i?691:393,route='M 719 542 H 823 Q 871 542 871 '+(i?590:494)+' V '+(i?643:441)+' Q 871 '+y+' 919 '+y+' H 1000';
  const color=i?金:绿;
  return <g key={i}><path d={route} fill="none" stroke="#405974" strokeWidth="6"/><path d={route} pathLength="1" fill="none" stroke={color} strokeWidth="7" strokeDasharray={进(p,.04+i*.34,.48+i*.34)+' 1'}/><circle cx="1000" cy={y} r="9" fill={color}/></g>
 })}
 </svg>;
}
export function 讲解({m,p,c}){
 const [a,b]=c.路径,k=m.构图,z=m.图注,q=进(p,.14,.65);
 if(k==='提问'||k==='收束'){
  const first=k==='提问';
  return <>
   <钟 x={129} y={210} s={565} p={p}/>
   <行 x={812} y={215} size={56} w={977} color={蓝} t={first?'一条消息，两个时间标签':a.函数+'(120)'} mono={!first}/>
   <行 x={802} y={323} w={1010} size={first?103:97} color={纸} t={first?z[0]:z[1]} mono={!first}/>
   <流 x={817} y={504} w={883} p={p} color={金}/>
   <行 x={804} y={557} w={950} size={116} color={绿} t={first?z[1]+'？':z[2]} style={{transform:'translateY('+18*(1-q)+'px)'}}/>
   <行 x={818} y={753} w={930} size={35} color={蓝} t={first?'消息列表    /    相对时间':'中文释义    /    未运行目标库'}/>
  </>;
 }
 if(k==='入口')return <>
   <行 x={125} y={158} size={54} color={金} t={m.标题}/>
   <行 x={113} y={309} size={119} mono w={1690} t={a.函数+'('+z[0]+')'}/>
   <流 x={125} y={517} w={1622} p={p}/>
   <行 x={122} y={589} size={91} w={1200} mono color={绿} t={z[2]}/>
   <行 x={1350} y={633} size={42} color={蓝} w={436} t={z[3]}/>
   <行 x={124} y={783} size={34} color={蓝} t={'time.py   /   L'+a.定义行+'     ·     数值输入，单位为秒'}/>
 </>;
 if(k==='对比'||k==='分流'){
   const choice=k==='对比';
   return <><题 t={m.标题} tag={choice?a.函数:b.函数}/>
    <叉 p={p}/>
    <行 x={112} y={447} w={600} center mono t={choice?'120':b.调用} size={choice?109:84} color={纸}/>
    <行 x={115} y={612} w={590} center size={43} color={蓝} t={choice?'相同的秒数':'按数量选词形'}/>
    {[0,1].map(i=><层 key={i} x={1054} y={291+298*i} w={740} h={205} style={{opacity:.74+.26*进(p,i*.37,.34+i*.37)}}>
      <行 x={0} y={0} w={726} size={46} color={i?金:绿} mono={choice} t={choice?z[i*2]:z[i]+'分支    ·    L'+c.源行[i]}/>
      <行 x={0} y={83} w={736} size={choice?58:70} mono t={choice?z[i*2+1]:z[i+2]}/>
      <线 x={0} y={198} w={660*进(p,.04+i*.4,.57+i*.4)} color={i?金:绿}/>
    </层>)}
   </>;
 }
 if(k==='顺序'||k==='例外'){
  const zero=k==='例外';
  const names=zero?[z[0],z[1],z[2]]:[a.函数,b.函数,a.函数];
  return <><题 t={m.标题} tag={zero?'L305 – L308':'L302 – L308'}/>
    <流 x={223} y={528} w={1474} p={p} color={金}/>
    {names.map((t,i)=>{
      const x=96+i*581,color=i===1?金:绿;
      return <层 x={x} y={313} key={i} w={552} h={470}>
        <行 x={0} y={38} w={552} center mono={!zero||i>0} t={t} size={zero?72:63} color={纸}/>
        <层 x={247} y={187} w={58} h={58} style={{background:color,border:'10px solid #122438',borderRadius:60,boxSizing:'border-box'}}/>
        <行 x={0} y={296} w={552} center t={zero?['默认精度','很短的瞬间',z[3]][i]:z[i]} size={52} color={color}/>
        {!zero&&<行 x={0} y={397} w={552} center mono t={z[i+3]} size={43} color={蓝}/>}
      </层>
    })}
  </>;
 }
 if(k==='分段')return <><题 t={m.标题} tag={b.函数}/>
    <行 x={128} y={301} size={50} color={蓝} t={z[4]+'      ·      按分钟计算'}/>
    <层 x={142} y={493} w={1620} h={13} style={{background:'#496383',borderRadius:20}}/>
    <层 x={460} y={493} w={1002} h={13} style={{background:绿}}/>
    {[[460,z[0]+' 秒'],[1462,z[2]+' 秒']].map(([x,t])=><React.Fragment key={x}>
     <线 x={x} y={475} w={4} h={51} color={纸}/>
     <行 x={x-144} y={548} w={288} size={44} center color={蓝} t={t}/>
    </React.Fragment>)}
    <层 x={185+650*q} y={385} w={270} h={105}>
     <行 x={0} y={0} size={63} w={270} color={金} center t={z[1]+' 秒'}/>
     <线 x={131} y={92} h={48} w={8} color={金}/>
    </层>
    <行 x={120} y={675} size={82} color={纸} t={z[3]+' 分钟'}/>
    <行 x={1274} y={760} size={33} w={536} color={蓝} t="区间示意，未按比例绘制"/>
 </>;
 if(k==='实截')return <><题 t={m.标题} tag="AST  /  Python"/>
   <层 x={164} y={294} w={1592} h={472} style={{background:'#30495e',boxShadow:'0 22px 54px #050d1b'}}>
    <图 name="本机实截" x={16} y={16} w={1560} h={440}/>
    <线 x={16} y={294+66*(1-进(p,.25,.77))} h={62} w={9} color={金}/>
    <线 x={16} y={453} w={1560*p} h={5}/>
   </层>
   <行 x={175} y={804} size={36} color={蓝} t={'本机输出页实截    /    对照 L'+c.源行[0]+' 和 L'+c.源行[1]+'    ·    未运行仓库代码'}/>
 </>;
 throw Error('未知镜头');
}
