import React from 'react';
import {格,文,薄荷,金,淡,深,灰,白,划线,缓,数} from './版式';
export function 开课({a,p}){
 const max=Math.max(1,...a.数据);
 return <>
 <文 x={108} y={237} w={670} size={36} c={薄荷}>本节目标　/　用函数求平均数</文>
 <文 x={103} y={326} w={825} size={112} style={{translate:'0 '+(24*(1-缓(p,0,.3)))+'px'}}>这四天，</文>
 <文 x={103} y={482} w={850} size={112}>每天读多久<span style={{color:金}}>？</span></文>
 <划线 x={337} y={630} w={438} p={缓(p,.14,.78)}/>
 <文 x={110} y={721} w={755} size={40} c={淡} b={500}>记录分钟数　 →　求日均　 →　改值验证</文>
 <div style={{...格(990,258,792,538),borderBottom:'4px solid '+灰}}>
 {[0,1,2,3].map(i=><div key={i} style={{...格(0,72+i*115,792,1),borderTop:'2px dashed #315258'}}/>)}
 {a.数据.map((v,i)=>{
 const h=(350*v/max)*缓(p,.025+.1*i,.55+.11*i);
 return <React.Fragment key={i}>
 <div style={{...格(i*191+52,535-h,130,h),background:i===3?金:薄荷,borderRadius:'11px 11px 0 0',overflow:'hidden'}}>
 {[14,25].map(o=><div key={o} style={{...格(0,o,130,4),background:深,opacity:.38}}/>)}
 <div style={{...格(53,45,24,h-84>0?h-84:0),background:'#143e41',borderRadius:12,opacity:.35}}/></div>
 <文 x={i*191+42} y={436-h} w={150} size={64} mono c={i===3?金:薄荷} align="center">{v}</文>
 <文 x={i*191+36} y={554} w={162} c={淡} size={32} align="center">周{'一二三四'[i]}</文>
 </React.Fragment>
 })}
 <文 x={0} y={-5} w={480} size={33} c={淡}>阅读时长　/　分钟</文>
 <svg style={格(-30,0,870,535)}><path d={'M 24 '+(535-350*Number(a.均值)/max)+' h '+830*缓(p,.37,1)} stroke={白} strokeDasharray="14 11" strokeWidth={4}/></svg>
 </div></>
}
