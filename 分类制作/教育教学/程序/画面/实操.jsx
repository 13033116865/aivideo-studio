import React from 'react';
import {Img,staticFile} from 'remotion';
import {格,文,薄荷,金,淡,深,灰,白,划线,缓,数} from './版式';
export function 实操({a,p,m,标注}){
 const i=m.序;const j=m.切换.filter(z=>p>=z).length-1;
 const name=m.状态[j];
 const 词={
  1:['步骤  01 / 05','B2 → B5','一行一天，单位是分钟'],
  2:['步骤  02 / 05','B6','结果放在四条记录下方'],
  3:['步骤  03 / 05','=AVERAGE(','函数名后紧跟左括号'],
  4:['步骤  04 / 05','B2:B5','从 B2 到 B5，含两端'],
  5:['步骤  05 / 05',j===0?'=AVERAGE(B2:B5)':a.均值+' 分钟',j===0?'右括号收尾，再按回车':'B6 显示四天的平均数'],
  6:['验证  /  四天',a.总和+' ÷ 4','总时长除以天数'],
  8:[j===0?'答案  /  实际重算':'答案  /  选 '+a.答案,j===0?a.数据[3]+' → '+a.新值:a.新均值+' 分钟',j===0?'只修改周四这一格':'公式没变，结果更新']
 }[i];
 const 小字=词[1].length>12?55:词[1].length>8?79:94;
 const row=i===1?Math.max(0,j-1):i===4?1.5:i===8&&p<.56?3:4;
 const y=188+310+row*62;
 const u=缓(p,0,.4);
 return <>
 <文 x={107} y={222} w={639} size={34} c={薄荷} mono>{词[0]}</文>
 <文 style={{translate:(16*Math.pow(1-p,1.5))+"px 0"}} x={101} y={315} w={658} size={79}>{m.标题}</文>
 <文 style={{translate:(16*Math.pow(1-p,1.5))+"px 0"}} x={105} y={472} w={646} size={小字} c={金} mono>{词[1]}</文>
 <划线 x={106} y={605} w={Math.min(584,Math.max(125,词[1].length*小字*.63))} p={缓(p,.04,.86)}/>
 <文 x={108} y={669} w={635} size={39} c={淡}>{词[2]}</文>
 {i===1?<div style={{...格(110,756,570,64),display:'flex',gap:34}}>{a.数据.map((v,k)=><span key={k} style={{font:'600 44px Menlo',color:k<j?薄荷:淡,opacity:k<j?1:.4}}>{v}</span>)}</div>:null}
 {i===4?<文 x={107} y={755} w={600} size={32} c={金}>不要把结果格 B6 算进去</文>:null}
 {i===6?<文 x={106} y={738} w={600} size={54} c={薄荷} mono>= {a.均值} 分钟</文>:null}
 <div style={{...格(784,188,1024,656),borderRadius:22,overflow:'hidden',boxShadow:'0 19px 65px #00101588',outline:'2px solid #87d4b855'}}>
 <Img src={staticFile(name+'.png')} style={{width:1024,height:656}}/>
 </div>
 {标注==='标准'?<>
 {i===4?<div style={{...格(1300,470,500,241),outline:'5px solid #00a57f',borderRadius:10,opacity:.65+.33*Math.sin(p*Math.PI)}}/>:null}
 <svg style={格(1618+48*(1-u)+12*Math.sin(6.28*p),y-58+16*(1-u),174,124)} viewBox="0 0 174 124">
 <circle cx="73" cy="58" r={23+30*((p*2)%1)} stroke="#dd6322" strokeWidth={5} fill="none" opacity={.85*(1-(p*2)%1)}/>
 <path d="M74 58L124 60L110 72L133 95L120 108L97 85L85 100Z" stroke={白} strokeWidth="5" strokeLinejoin="round" fill={深}/></svg></>:null}
 <文 x={784} y={864} w={1024} size={26} c={淡} b={500}>本地练习页　/　真实交互状态截图</文>
 </>
}
