import React from 'react';
import {格,画,日轮,缓} from './共用';
export const 全景=({图,镜,进,牌})=>{
 const t=镜.运动==='拉远'?进:1-进;
 return <>
 <日轮 色={牌.点色} x={134-140*t} y={480-240*t} r={374} 进={t}/>
 <div style={{...格(272,99,1376,774),transform:'perspective(2800px) rotateY('+(-6+5*t)+'deg) rotateZ('+(-2+1.8*t)+'deg) scale('+(1.036-.035*缓(t,0,.55)-.048*t)+')',boxShadow:'4px 22px 51px #10323955',overflow:'hidden',borderRadius:8}}>
  <画 名={图[0]} 置="contain" 样={{background:牌.纸色}}/>
 </div>
 </>
};
