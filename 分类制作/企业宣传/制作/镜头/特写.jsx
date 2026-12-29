import React from 'react';
import {格,画,标题,缓} from './共用';
export const 特写=({图,镜,进,内})=>{
 const s=1.29+.05*进+(镜.运动==='推近'?.13*进:0);
 return <>
 <画 名={图[0]} 样={{...格(-312-(镜.运动==='横移'?185*进:60*进),-331-26*进,1880*s,1200*s)}}/>
 <div style={{...格(0,0,1920,910),background:'linear-gradient(70deg,#16122c80 0%,transparent 48%)'}}/>
 <svg style={格(0,0,1920,910)}>
 {Array.from({length:22},(_,i)=><path key={i} d={'M '+(790+28*i+250*进)+' '+(570+6*i)+' h '+(65+77*Math.cos(进*5+i))} stroke="#ffdb9e" strokeWidth={2} opacity={.32*(.5+.5*Math.sin(i+进*9))}/>)}
 </svg>
 <标题 镜={镜} 进={进} 反/>
 </>
};
