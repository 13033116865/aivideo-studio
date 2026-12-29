import React from 'react';
import {格,画,标题,缓} from './共用';
export const 开场=({图,镜,进})=>{
 const t=镜.运动==='推近'?进:1-进;
 return <>
 <画 名={图[0]} 样={{...格(-475-62*t, -381-95*t,2540+230*t,1621+147*t)}}/>
 <div style={{...格(0,0,1920,910),background:'linear-gradient(130deg,transparent 53%,#051e3077)'}}/>
 <svg width="1920" height="910" style={格(0,0,1920,910)}>
  <g fill="none" stroke="#fff6ca" strokeWidth="1.5">
   {[0,1,2].map(j=><circle key={j} cx={268+5*t} cy={282-34*t} r={252+32*j+21*t} opacity={.75-j*.16} strokeDasharray="1750" strokeDashoffset={1748*(1-缓(进,.04,.67))} transform={'rotate('+(-95+70*t)+' 268 260)'}/>)}
  </g>
 </svg>
 <标题 镜={镜} 进={进}/>
 </>
};
