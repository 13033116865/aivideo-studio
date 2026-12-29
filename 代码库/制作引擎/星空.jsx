import React from 'react';
import {Img,staticFile,useCurrentFrame} from 'remotion';
export const 白='#fff3dc', 金='#ffc869', 蓝='#79ebeb', 红='#ff7259';
export const 字='PingFang SC, Hiragino Sans GB, sans-serif';
export const 数='Avenir Next, Helvetica Neue, sans-serif';
export const 格=(x,y,w,h)=>({position:'absolute',left:x,top:y,width:w,height:h});
export const 平滑=(x)=>{const t=Math.min(1,Math.max(0,x));return t*t*(3-2*t)};
export const 天幕=()=>{
 const t=useCurrentFrame();
 return <><Img src={staticFile('星野.png')} style={{...格(0,0,1920,1080),transform:'scale('+(1.025)+')'}}/>
 {Array.from({length:33},(_,i)=><div key={i} style={{...格((i*653+135)%1920,(i*313+11)%1040,3,3),background:白,boxShadow:'0 0 9px 2px #a0d5fe',borderRadius:'50%',opacity:.44+.36*Math.cos(t*.056+i)}}/>)}</>
};
export const 球体=({x,y,r,地=false,角=0,点=false,亮=1})=>{
 const t=useCurrentFrame();
 return <div style={{...格(x-r,y-r,2*r,2*r),borderRadius:'50%',boxShadow:地?'0 0 38px #1c93dc88':'0 0 '+Math.ceil(r*.4)+'px #afc6ff24'}}>
  <div style={{...格(0,0,2*r,2*r),transform:'rotate('+角+'rad)'}}>
  <Img src={staticFile(地?'地球.png':'月岩.png')} style={{width:2*r,height:2*r}}/>
  </div>
  <div style={{...格(0,0,2*r,2*r),borderRadius:'50%',background:'linear-gradient(118deg,transparent 47%,#02133166 77%,#061125f0 99%)',boxShadow:'inset 1px 1px 3px #fff8'}}/>
  {点 && <div style={{...格(0,0,2*r,2*r),transform:'rotate('+角+'rad)',opacity:亮}}>
   <div style={{...格(r*.04,r-1.5,r*.96,3),background:红}}/>
   <div style={{...格(r-4,r-4,8,8),background:白,borderRadius:8}}/>
   <div style={{...格(r*.19-10,r-10,20,20),borderRadius:'50%',background:红,border:'3px solid #fff3e5',boxShadow:'0 0 0 '+(7+3*Math.sin(t*.19))+'px #ff75504d,0 0 28px #ff563c'}}/>
  </div>}
 </div>
};
export const 刻盘=({x,y,r,度=0,颜色=金})=><svg style={{...格(x-r-40,y-r-40,2*r+80,2*r+80),overflow:'visible'}}><g transform={'translate('+(r+40)+' '+(r+40)+')'}>
 <circle r={r} stroke="#bdd7e966" strokeWidth="2" fill="none"/>
 <circle r={r} stroke={颜色} strokeWidth="4" transform="scale(1 -1)" pathLength={1} strokeDasharray={度+' 1'} opacity=".85" fill="none"/>
 {Array.from({length:72},(_,i)=><line key={i} x1={r+10} x2={r+(i%9===0?29:15)} stroke={i%9===0?白:'#99c8e4'} strokeWidth={i%9===0?2:1} opacity={i%9===0?.7:.38} transform={'rotate('+i*5+')'}/>)}
 </g></svg>
