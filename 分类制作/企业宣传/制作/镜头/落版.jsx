import React from 'react';
import {格,画} from './共用';
export const 落版=({帧,进,牌})=><>
 <svg style={格(0,0,1920,910)}>
  {[0,1].map(j=><g key={j} transform={j?'translate(1920 910) rotate(180)':''}>
   <circle cx={-33+72*进} cy={146+28*Math.sin(帧*Math.PI/48)} r="186" fill={牌.点色}/>
   {Array.from({length:18},(_,i)=>{
     const y=327+i*25+28*Math.sin(帧*2*Math.PI/96+.16*i);
     return <path key={i} d={'M -52 '+y+' C 120 '+(y-150)+' 126 '+(y+130)+' 304 '+(y-38)} fill="none" stroke={牌.主色} strokeWidth={i%6===0?8:2.5} opacity={1-i*.032}/>
   })}
  </g>)}
 </svg>
 <画 名="落版.png" 样={格(340,160,1240,576)}/>
</>;
