import React from 'react';
import {格,画,日轮,缓} from './共用';
export const 展陈=({图,进,牌})=><>
 <日轮 色={牌.点色} x={1080-204*进} y={516} r={422} 进={进}/>
 {[0,2,1].map(i=>{
  const d=i-1,t=缓(进,0,.49+.09*i);
  return <div key={i} style={{...格(488+d*(492*t+26*进),167+d*d*(132-80*t)+29*Math.cos(进*3+i),944,606),padding:15,boxSizing:'border-box',background:'#fffbef',transform:'perspective(2700px) rotateY('+(d*-10*t)+'deg) rotateZ('+(d*(12*t-2)-2+3*进)+'deg) scale('+(1.04-.28*d*d+.037*进)+')',boxShadow:'2px 18px 45px #12262666'}}>
   <画 名={图[i]} 样={格(15,15,914,576)} 置="contain"/>
  </div>
 })}
</>;
