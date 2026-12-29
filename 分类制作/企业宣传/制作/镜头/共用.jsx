import React from 'react';
import {Img,staticFile,interpolate,Easing} from 'remotion';
export const 格=(left,top,width,height)=>({position:'absolute',left,top,width,height});
export const 缓=(t,a=0,b=1)=>interpolate(t,[a,b],[0,1],{easing:Easing.bezier(.35,.02,.25,1),extrapolateLeft:'clamp',extrapolateRight:'clamp'});
export const 画=({名,样,置='cover'})=><Img src={staticFile(名)} style={{...格(0,0,'100%','100%'),objectFit:置,...样}}/>;
export const 字体='"Songti SC","STSong","Hiragino Sans GB",serif';
export const 标题=({镜,进,反})=><div style={{...格(反?96:907,512,895,260),textAlign:反?'left':'right',color:'#fff8e2',textShadow:'0px 3px 20px #14262d65',whiteSpace:'nowrap'}}>
  <div style={{fontFamily:字体,fontWeight:700,fontSize:镜.标题.length<=4?157:85,letterSpacing:13,translate:'0 '+(58*(1-缓(进,0,.38)))+'px',opacity:缓(进,0,.31)}}>{镜.标题}</div>
  <div style={{position:'absolute',top:206,[反?'left':'right']:12,height:3,width:250*缓(进,.04,.48)+140*进,background:'#fff8e2'}}/>
</div>;
export const 日轮=({色,x,y,r,进})=><svg width="1920" height="910" style={格(0,0,1920,910)}>
 <circle cx={x} cy={y} r={r} fill={色}/>
 {Array.from({length:28},(_,i)=><circle key={i} cx={x} cy={y} fill="none" stroke={色} strokeWidth={1.6} strokeOpacity={.5-i*.013} r={r+23+i*17+21*进}/>)}
</svg>;
