import React from 'react';
import {Img,staticFile,interpolate,Easing} from 'remotion';
export const 墨='#102936',纸='#fff4dd',橙='#ff784c',绿='#59ddca',灰='#adcbc5',单='Menlo, monospace';
export const 进=(p,a=0,b=1)=>interpolate(p,[a,b],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.32,.02,.2,1)});
export const 层=({x=0,y=0,w,h,style,children})=><div style={{position:'absolute',left:x,top:y,width:w,height:h,...style}}>{children}</div>;
export const 字=({x,y,w,size,color=纸,weight=600,mono=false,center=false,children,style})=><div data-text="1" style={{position:'absolute',left:x,top:y,width:w,lineHeight:1.32,fontSize:size,color,fontWeight:weight,fontFamily:mono?单:'inherit',textAlign:center?'center':'left',whiteSpace:'pre',...style}}>{children}</div>;
export const 图=({name,x,y,w,h,style})=><Img src={staticFile(name+'.png')} style={{position:'absolute',left:x,top:y,width:w,height:h,...style}}/>;
export const 线=({x,y,w,h=3,color=绿})=><层 x={x} y={y} w={w} h={h} style={{background:color}}/>;
export const 标题=({a,b,p})=><><字 x={114} y={147} w={1290} size={78} style={{transform:'translateY('+(10*(1-进(p,0,.2)))+'px)'}}>{a}</字>
 <字 x={1330} y={180} w={470} size={34} weight={500} color={绿} mono style={{textAlign:'right'}}>{b}</字></>;
