import React from 'react';
import {格,画,缓} from './共用';
export const 操作=({图,进,牌,内})=>{
 const k=缓(进,.04,.94)*(图.length-1),i=Math.round(k);
 const s=内?1.75+.09*进:1+.042*进;
 const left=内?1816-1440*s:240-32*进,top=内?498-405*s:50;
 return <>
 <div style={{...格(left,top,1440*s,810*s),boxShadow:'3px 24px 42px #10323944',background:牌.纸色}}>
   <画 名={图[i]} 置="contain"/>
   {内&&<div style={{...格((1094+288*i/24)*s-38,405*s-38,76,76),borderRadius:'100%',boxSizing:'border-box',border:'3px solid '+牌.点色,scale:1+.12*Math.cos(进*Math.PI*6)}}/>}
 </div>
 </>
};
