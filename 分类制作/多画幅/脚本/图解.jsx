import React from 'react';
import {日,地,射线,金,冰,白,灰,度} from './天体';

export const 字=({x=540,y,s=36,c=白,a='middle',w=600,children})=>
  <text x={x} y={y} fill={c} fontSize={s} fontWeight={w} textAnchor={a}
    dominantBaseline="central" style={{fontVariantNumeric:'tabular-nums',whiteSpace:'pre'}}>{children}</text>;
const 线=({x,z,y,c=灰,b=3})=><path d={`M${x} ${y}H${z}`} fill="none" stroke={c} strokeWidth={b} />;
const 轴球=({e,p,x,y,r,右,标=false})=><地 x={x} y={y} r={r} 向={右?-1:1} 角={e.倾角} 纬={e.纬度} p={p} 号={右?'夏':'冬'} 标={标}/>;

// 对照镜的两颗地球代表相隔半年的位置。竖版拆开两次观测，太阳和地球的相对方位不变。
function 对照({竖,e,p}){
  if(!竖)return <>
    <日 x={540} y={185} r={57} p={p}/>
    {[false,true].map(右=><g key={String(右)}>
      <射线 x={右?632:448} z={右?722:358} y={185} p={p} 数={5} 距={30}/>
      <轴球 {...{e,p,右}} x={右?850:230} y={185} r={112}/>
      <字 x={右?814:266} y={377} s={40} c={右?金:冰}>{右?'六月 · 北夏南冬':'十二月 · 北冬南夏'}</字>
    </g>)}
  </>;
  return <>{[true,false].map((右,i)=>{
    const y=212+i*460, x=右?258:822;
    return <g key={i}>
      <日 x={x} y={y} r={88} p={p}/>
      <射线 x={右?396:684} z={右?636:444} y={y} p={p} 数={5} 距={49}/>
      <轴球 {...{e,p,右}} x={1080-x} y={y} r={151}/>
      <字 x={x} y={y-172} s={46} c={右?金:冰}>{右?'六月至日':'十二月至日'}</字>
      <字 x={x} y={y+174} s={49}>{右?'北夏南冬':'北冬南夏'}</字>
    </g>
  })}</>;
}
function 距离({竖,p}){
  const y=竖?412:206, x=158+764*p;
  return <>
    {[0,1].map(i=><g key={i}>
      <字 x={i?776:304} y={竖?100:42} s={竖?56:44} c={i?冰:金}>{i?'七月初 · 远日点':'一月初 · 近日点'}</字>
      <字 x={i?776:304} y={竖?713:381} s={竖?58:46}>{i?'北夏　南冬':'北冬　南夏'}</字>
    </g>)}
    <线 x={158} z={922} y={y}/><线 x={158} z={x} y={y} c={金} b={7}/>
    {Array.from({length:7},(_,i)=><g key={i} transform={`translate(${158+i*764/6} ${y})`}>
      <path d="M0 -18V18" stroke={灰} strokeWidth="3"/>
      <字 x={0} y={84} s={34} c={灰}>{i+1} 月</字>
    </g>)}
    <circle cx={x} cy={y} r={43} fill="#102842" stroke={金} strokeWidth="4"/>
    <字 x={x} y={y} s={42}>{1+Math.round(6*p)}</字>
    {竖&&[158,922].map((xx,i)=><g key={i} stroke={i?冰:金} strokeWidth={2} strokeDasharray="6 12" opacity=".6">
      <path d={`M${xx} 172V342M${xx} 548V631`}/></g>)}
  </>;
}
function 倾角({竖,e,p}){
  const x=竖?625:616,y=竖?410:241,r=竖?222:152,a=e.倾角*度,k=竖?158:118;
  return <>
    <日 x={207} y={y} r={竖?74:66} p={p}/>
    <射线 x={竖?313:306} z={x-r-16} y={y} p={p} 数={5} 距={竖?52:40}/>
    <轴球 {...{e,p,x,y,r}} 右/>
    <path d={`M${x} ${竖?49:0}V${竖?755:431}`} stroke={金} strokeWidth="3" strokeDasharray="7 5"/>
    <path d={`M${x} ${y-k}A${k} ${k} 0 0 0 ${x-k*Math.sin(a)} ${y-k*Math.cos(a)}`} stroke={金} fill="none" strokeWidth="7"/>
    <字 x={x+(竖?70:100)} y={竖?55:26} s={竖?42:36} a="start" c={金}>轨道面法线</字>
    <字 x={x+(竖?70:135)} y={竖?144:92} s={竖?64:49} a="start">{e.倾角}°</字>
    <字 x={242} y={y+(竖?172:145)} s={竖?43:35} c={金}>太阳平行光</字>
    {竖&&<><线 x={112} z={968} y={756} c="#537593"/><字 y={805} s={36} c={灰}>与地球轨道面平行</字></>}
  </>;
}
function 至日({竖,e,p,行}){
  const 右=行.赤纬>0, y=竖?332:176, r=竖?208:117, x=右?750:330;
  return <>
    <日 x={右?235:845} y={y} r={竖?89:71} p={p}/>
    <射线 x={右?370:710} z={x+(右?-1:1)*(r+16)} y={y} p={p} 数={5} 距={竖?55:38}/>
    <轴球 {...{e,p,x,y,r,右}} 标/>
    {['北','南'].map((h,i)=><g key={h}>
      <字 x={i?781:299} y={竖?679:350} s={竖?45:34} c={i?冰:金}>{h}纬 {e.纬度}°</字>
      <字 x={i?781:299} y={竖?777:408} s={竖?66:45}>{行[h].昼长.toFixed(1)} 小时</字>
    </g>)}
  </>;
}
function 高度({竖,行,e,p}){
  return <>{['北','南'].map((h,i)=>{
    const 角=行[h].高度,a=角*度,c=i?冰:金,L=竖?312:208;
    const x=竖?481:141+i*472,y=竖?339+i*419:387;
    const 点=t=>[x+t*Math.cos(a),y-t*Math.sin(a)];
    const [sx,sy]=点(L),[ax,ay]=点(91);
    return <g key={h}>
      <字 x={竖?248:313+i*459} y={竖?y-222:32} s={竖?46:38} c={c}>{h}纬 {e.纬度}°</字>
      <字 x={竖?248:313+i*459} y={竖?y-111:104} s={竖?78:61}>{角.toFixed(1)}°</字>
      <path d={`M${x} ${y}h91A91 91 0 0 0 ${ax} ${ay}Z`} fill={c} fillOpacity=".2" stroke={c} strokeWidth="3"/>
      <线 x={x-25} z={x+(竖?485:372)} y={y}/>
      <path d={`M${x} ${y}L${sx} ${sy}`} stroke={c} strokeWidth="5"/>
      <日 x={sx} y={sy} r={竖?36:25} p={p}/>
      {Array.from({length:5},(_,k)=>{
        const [cx,cy]=点((L-36)*(1-((p*2+k/5)%1)));
        return <circle key={k} cx={cx} cy={cy} r="5" fill={白}/>;
      })}
      {竖&&<字 x={848} y={y+43} s={34} c={灰}>当地地平线</字>}
    </g>
  })}</>;
}
function 光束({竖,p}){
  return <>{[90,30].map((h,i)=>{
    const w=(竖?158:98)/Math.sin(h*度),b=竖?235:158,dx=b/Math.tan(h*度);
    const x=竖?(i?709:540):(i?836:247), y=竖?292+i*426:272;
    return <g key={h}>
      <path d={`M${x-w/2} ${y}h${w}l${-dx} ${-b}h${-w}Z`} fill={金} opacity=".18"/>
      {Array.from({length:7},(_,k)=>{
        const z=x-w/2+w*k/6,q=(p*2)%1;
        return <g key={k}><path d={`M${z} ${y}l${-dx} ${-b}`} stroke={金} strokeWidth="3"/>
          <circle cx={z-dx*(1-q)} cy={y-b*(1-q)} r="6" fill={白}/></g>
      })}
      <线 x={竖?117:Math.max(85,x-217)} z={竖?963:Math.min(987,x+158)} y={y}/>
      <线 x={x-w/2} z={x+w/2} y={y} c={金} b={12}/>
      <字 x={竖?540:(i?758:322)} y={y+82} s={竖?46:34}>{h}°　·　相对宽度 {i+1}</字>
    </g>
  })}</>;
}
function 昼长({竖,e,p,行}){
  return <>{['北','南'].map((h,i)=>{
    const l=行[h].昼长, c=i?冰:金, x=126, w=828, y=竖?215+i*400:100+i*208;
    return <g key={h}>
      <字 x={x} y={y-(竖?98:49)} s={竖?51:38} c={c} a="start">{h}纬 {e.纬度}°</字>
      <字 x={x+w} y={y-(竖?98:49)} s={竖?68:47} a="end">{l.toFixed(1)} 小时</字>
      <rect x={x} y={y} width={w} height={竖?100:55} rx={10} fill="#244566"/>
      <rect x={x+w*(.5-l/48)} y={y} width={w*l/24} height={竖?100:55} fill={c}/>
      <path d={`M${x+w*p} ${y-7}v${竖?114:69}`} stroke={白} strokeWidth="8"/>
      {[0,6,12,18,24].map(t=><字 key={t} x={x+w*t/24} y={y+(竖?151:92)} s={竖?37:29} c={灰}>{t}</字>)}
    </g>
  })}</>;
}
export const 图解={对照,距离,倾角,至日,高度,光束,昼长,二分:昼长,总结:对照};
