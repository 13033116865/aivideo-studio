import React from 'react';
import {useCurrentFrame,interpolate} from 'remotion';
import {格,白,蓝,金,红,数,球体,刻盘,平滑} from './星空';
export const 开场=({序,进度,标题})=>{
 const 帧=useCurrentFrame();
 const 标记=序===1;
 const r=标记?279+进度*26:353+进度*28;
 const 角=标记?0:-.05-.24*进度;
 const x=1365,y=510;
 return <>
 <刻盘 x={x} y={y} r={r+47} 度={.13+.13*进度} 颜色={标记?红:金}/>
 <球体 x={x} y={y} r={r} 角={角} 点={标记} 亮={平滑(进度*5)}/>
 {标记 && <>
 <div style={{...格(869,509,x-r*.81-869,2),background:'repeating-linear-gradient(90deg,#ff947b 0 9px,transparent 9px 18px)'}}/>
 <球体 地 x={870} y={510} r={76}/>
 </>}
 <div style={{...格(137,277,880,480),transform:'translateY('+interpolate(帧,[0,20],[18,0],{extrapolateRight:'clamp'})+'px)'}}>
 <div style={{color:标记?红:金,fontSize:32,fontWeight:600,letterSpacing:6}}>{标记?'观测方法':'月球的秘密'}</div>
 <div style={{fontSize:标记?98:121,fontWeight:800,letterSpacing:-4,lineHeight:1.22,marginTop:26,color:白}}>{标记?'标出':标题==='多久一圈？'?'月球公转':'月球也会'}<br/><span style={{color:标记?红:金}}>{标记?'朝地的一侧':标题}</span></div>
 <div style={{fontSize:34,color:'#bdd1e3',letterSpacing:2,marginTop:32}}>{标记?'红点固定在月面上':'把星空当作静止的背景'}</div>
 </div>
 </>
}
