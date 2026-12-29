// 取自核准四季片日照镜的日、地、射线，保留同一地轴和受光计算。
import React from 'react';
export const 金='#ffca6c',冰='#7de5fa',白='#fffaeb',灰='#aecbe1',橘='#ff9564',度=Math.PI/180;
const 日=({x,y,r,p})=><g transform={'translate('+x+','+y+')'}>
 <circle r={r*2.35} fill="url(#晕)"/>
 {[1.12,1.25,1.4].map((k,i)=><circle key={i} r={r*(k+.045*Math.sin(p*5+i))} fill="none" stroke={金} opacity={.42-i*.11} strokeWidth="2"/>)}
 <circle r={r} fill="url(#光球)"/>
 {Array.from({length:70},(_,i)=><path key={i} transform={'rotate('+(360*i/70+7*p)+')'} d={'M0 '+(r+8)+'v'+(i%3===0?24:7)} stroke={金} opacity=".59" strokeWidth="3"/>)}
 </g>;
const 地=({x,y,r,向,角,纬,p,号,标=true})=>{
 const theta=-角*度;
 const 赤=向===-1?角:-角;
 const id='圈'+号;
 return <g transform={'translate('+x+','+y+')'}>
 <defs><clipPath id={id}><circle r={r}/></clipPath></defs>
 <circle r={r+18} fill="#5189d1" opacity=".13"/>
 <g clipPath={'url(#'+id+')'}>
 <circle r={r} fill="url(#海)"/>
 <g transform={'rotate('+(-角)+')'}>
 {Array.from({length:11},(_,i)=><path key={i} d={Array.from({length:61},(_,a)=>{
 const L=((i*180/11+p*48)%180-90)*度,lat=(a*3-90)*度;
 return (a?'L':'M')+(r*Math.cos(lat)*Math.sin(L))+','+(-r*Math.sin(lat))}).join(' ')} fill="none" stroke="#9cf0ff" opacity=".46" strokeWidth={1.6}/>)}
 {[-75,-60,-45,-30,-15,0,15,30,45,60,75].map(a=><line key={a} x1={-r*Math.cos(a*度)} x2={r*Math.cos(a*度)} y1={-r*Math.sin(a*度)} y2={-r*Math.sin(a*度)} stroke={a===0?'#fff2cc':'#a8eafa'} strokeWidth={a===0?3:1.4} opacity={a===0?.95:.44}/>)}
 {[-1,1].map(k=><path key={k} d={'M'+(-r)+','+(-k*r*.91)+'h'+r*2+'v'+(-k*r)+'h'+(-r*2)+'z'} fill="#d7fafc" opacity=".72"/>)}
 </g>
 <rect x={向===-1?0:-r} y={-r} width={r} height={2*r} fill="#041631" opacity=".83"/>
 <line x1="0" y1={-r} x2="0" y2={r} stroke="#e7f9ff" opacity=".44" strokeWidth="2" strokeDasharray="6 8"/>
 {标&&[1,-1].map(k=><g key={k} transform={'rotate('+(-角)+')'}>
 <line x1={-r*Math.cos(纬*度)} x2={r*Math.cos(纬*度)} y1={-k*r*Math.sin(纬*度)} y2={-k*r*Math.sin(纬*度)} stroke={k===1?金:冰} strokeWidth="4.3"/>
 </g>)}
 </g>
 <circle r={r} fill="none" stroke="#92def3" strokeWidth="3"/>
 <g transform={'rotate('+(-角)+')'}>
 <line x1="0" y1={-r-45} x2="0" y2={r+45} stroke={白} strokeWidth="3" strokeDasharray="11 6"/>
 <circle cy={-r} r="7" fill={白}/><text x="-12" y={-r-53} fontSize="27" fill={白}>北</text>
 </g>
 {标&&[1,-1].map(k=>{
 const lat=k*纬*度,X=向*r*Math.cos(lat),Y=-r*Math.sin(lat);
 const xx=X*Math.cos(theta)-Y*Math.sin(theta),yy=X*Math.sin(theta)+Y*Math.cos(theta);
 return <g key={k}><circle cx={xx} cy={yy} r={14+4*Math.sin(p*9)} fill="none" stroke={k===1?金:冰} strokeWidth="2"/><circle cx={xx} cy={yy} r="8" fill={k===1?金:冰}/></g>})}
 </g>
}
const 射线=({x,z,y,p,数=7,距=63})=><g>
 {Array.from({length:数},(_,i)=>{
 const h=y+(i-(数-1)/2)*距,向=Math.sign(z-x);
 return <g key={i}><path d={'M'+x+','+h+'H'+z} stroke={金} opacity=".37" strokeWidth="2"/>
 {[0,1].map(k=>{const t=(p*1.2+k*.5+.12*i)%1,xx=x+(z-x)*t;return <path key={k} d={'M'+(xx-向*34)+','+h+'h'+向*34+'l'+(-向*12)+',-8m'+(向*12)+',8l'+(-向*12)+',8'} stroke={金} strokeWidth="3" fill="none" opacity={.9*Math.sin(t*Math.PI)}/>})}
 </g>})}
 </g>;
export {日,地,射线};
