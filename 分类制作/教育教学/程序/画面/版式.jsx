import React from 'react';
import {interpolate,Easing} from 'remotion';
export const 薄荷='#8df1bb',金='#ffce75',白='#fffef9',淡='#afcccb',深='#081e24',灰='#3a5b5f',宋='"Songti SC",serif',字='"PingFang SC","Heiti SC",sans-serif',数='Menlo,"PingFang SC",monospace';
export const 格=(left,top,width,height)=>({position:'absolute',left,top,width,height});
export const 缓=(t,a=0,b=1)=>interpolate(t,[a,b],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.2,.76,.22,1)});
export const 文=({x,y,w,size=40,c=白,b=600,mono=false,align='left',children,style={}})=>
 <div style={{...格(x,y,w),fontFamily:mono?数:字,fontSize:size,lineHeight:1.24,color:c,fontWeight:b,whiteSpace:'nowrap',textAlign:align,...style}}
 ref={el=>{if(el&&el.scrollWidth>el.clientWidth+2)throw Error('文字越界 '+el.textContent)}}>{children}</div>;
export function 划线({x,y,w,p,c=金}){return <svg style={格(x,y,w,24)} viewBox="0 0 500 24" preserveAspectRatio="none">
 <path d="M6 17 Q165 -1 494 10" fill="none" stroke={c} strokeWidth="7" strokeLinecap="round" pathLength="1" strokeDasharray={p+' 1'}/></svg>}
export const 图标=()=> <svg style={格(101,65,57,52)} viewBox="0 0 57 52">
 <path d="M2 6Q16 3 26 11V48Q14 40 2 43Z" fill={薄荷}/><path d="M30 11Q43 3 55 6V43Q43 39 30 48Z" fill={金}/>
 <path d="M9 16L19 19M9 24L19 27M37 19L47 16M37 27L47 24" stroke={深} strokeWidth="3"/></svg>;
