import React from 'react';
import {格,白,蓝,金,红,数,球体,刻盘,平滑} from './星空';
export const 结尾=({序,进度,天数,月相})=>{
 const 比例=序===5?平滑(进度):序===6?进度:1;
 const a=-2*Math.PI*比例;
 const x=1332,y=500,r=316;
 const 末=序===7;
 const 行=序===5?'相对远处的恒星':序===6?'从满月到下一次满月':'从地球上看';
 const 明暗=进度*2*Math.PI;
 const 相位=进度<.125||进度>.875?'满月':进度<.375?'下弦月附近':进度<.625?'新月附近':'上弦月附近';
 return <>
 {序===6 ? <>
  <刻盘 x={x} y={y-20} r={303} 度={进度} 颜色={金}/>
  <球体 x={x} y={y-20} r={259}/>
  <svg style={格(x-260,y-280,520,520)} viewBox="-260 -260 520 520">
    <path fill="#031022" opacity=".95" d={'M0 -259 A259 259 0 0 '+(进度<.5?1:0)+' 0 259 A'+Math.max(.01,Math.abs(259*Math.cos(明暗)))+' 259 0 0 '+((进度<.5)===(Math.cos(明暗)>0)?0:1)+' 0 -259Z'}/>
  </svg><div style={{...格(x-297,832,594,63),textAlign:'center',color:金,fontSize:37}}>{相位}</div></>:!末?<><刻盘 x={x} y={y} r={r} 度={比例} 颜色={蓝}/>
 <球体 地 x={x} y={y} r={112}/>
 <球体 x={x+Math.cos(a)*r} y={y+Math.sin(a)*r} r={63} 角={a} 点/></>:<>
 <刻盘 x={x} y={y} r={370} 度={1} 颜色={蓝}/>
 <球体 x={x+16*Math.sin(进度*6.28)} y={y} r={314} 角={.068*Math.sin(进度*6.28)} 点/>
 </>}
 <div style={{...格(135,267,800,520)}}>
 <div style={{fontSize:37,fontWeight:500,color:'#bdd6e6',letterSpacing:4}}>{行}</div>
 {末?<div style={{fontSize:103,color:白,fontWeight:700,lineHeight:1.32,marginTop:36}}>大致同一面<br/><span style={{color:蓝}}>也有微微摆动</span></div>:
 <><div style={{fontFamily:数,lineHeight:1.18,fontWeight:700,fontSize:214,color:序===5?蓝:金,letterSpacing:-9}}>{序===5?天数:月相}<span style={{fontSize:73,letterSpacing:2}}> 天</span></div>
 <div style={{fontSize:56,fontWeight:600,color:白,marginTop:27}}>{序===5?'公转一圈，自转一圈':'月相变化的周期'}</div></>}
 <div style={{height:4,width:560,background:'#6c92b453',marginTop:41}}><div style={{width:(末?100:比例*100)+'%',background:蓝,height:4}}/></div>
 </div>
 </>
}
