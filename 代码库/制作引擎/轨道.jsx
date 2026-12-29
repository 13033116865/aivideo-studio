import React from 'react';
import {格,白,蓝,金,红,数,球体,刻盘} from './星空';
export const 轨道=({比例,序,进度,半径})=>{
 const a=-Math.PI*2*比例,y=530;
 return <>
 <div style={{...格(959,201,2,617),background:'linear-gradient(transparent,#aecde150 28%,#aecde150 72%,transparent)'}}/>
 {[false,true].map((同步,i)=>{
  const x=i===0?518:1402;
  const mx=x+Math.cos(a)*半径,my=y+Math.sin(a)*半径;
  const 旋=同步?a:0;
  const 放大=序===3?Math.pow(Math.sin(Math.PI*进度),2):0;
  const R=55+放大*46;
  const 动向=同步?1:-1;
  const 标线=mx+动向*(R+13);
  const 端点=标线+动向*(28+25*(.5-.5*Math.cos(进度*6*Math.PI)));
  const 色=同步?蓝:金;
  return <React.Fragment key={i}>
  <div style={{...格(x-392,128,784,91),fontSize:61,fontWeight:700,textAlign:'center',color:色}}>{同步?'实际 · 同步自转':'假设 · 不自转'}</div>
  <刻盘 x={x} y={y} r={半径} 度={比例} 颜色={色}/>
  <svg width="1920" height="1080" style={格(0,0,1920,1080)}>
  <line x1={x} y1={y} x2={mx} y2={my} stroke="#e6f6ff93" strokeWidth="2" strokeDasharray="7 7"/>
  {序===3?<g opacity={Math.min(1,放大*5)}>
   <circle cx={mx} cy={my} r={R+11} stroke={色} strokeWidth="3" fill="none"/>
   <line x1={标线} x2={端点} y1={my} y2={my} stroke={红} strokeWidth={6} strokeLinecap="round"/>
   <path d={'M '+(端点-13*动向)+' '+(my-12)+' L'+端点+' '+my+' L'+(端点-13*动向)+' '+(my+12)} stroke={红} strokeWidth={6} strokeLinejoin="round" strokeLinecap="round" fill="none"/>
   </g>:null}
  <path d={'M '+(mx-Math.cos(旋)*59)+' '+(my-Math.sin(旋)*59)+' l '+(-Math.cos(旋)*24)+' '+(-Math.sin(旋)*24)} stroke={红} strokeWidth={4}/>
  </svg>
  <球体 地 x={x} y={y} r={74}/>
  <球体 x={mx} y={my} r={R} 角={旋} 点/>
  <div style={{...格(x-329,855,658,66),textAlign:'center',fontSize:36,fontWeight:600,color:白}}>
  {序===3?<span style={{color:同步?蓝:红}}>{同步?'红点朝向地球':'红点背向地球'}</span>:<>自转 <span style={{color:色,fontFamily:数,fontVariantNumeric:'tabular-nums',fontSize:42}}>{同步?Math.round(360*比例):0}°</span></>}
  </div>
  </React.Fragment>
 })}
 <div style={{...格(849,279,222,172),textAlign:'center',background:'#0b1b31',borderRadius:95,border:'1px solid #bdd7e930',paddingTop:30,boxSizing:'border-box'}}>
 <div style={{fontSize:26,color:'#a2bfd1',letterSpacing:4}}>公转角度</div>
 <div style={{fontFamily:数,fontSize:61,fontWeight:600,fontVariantNumeric:'tabular-nums',color:白}}>{Math.round(360*比例)}°</div>
 </div>
 </>
}
