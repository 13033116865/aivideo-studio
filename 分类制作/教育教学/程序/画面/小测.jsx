import React from 'react';
import {格,文,薄荷,金,淡,深,灰,白,划线,缓,数} from './版式';
export function 小测({a,p,m}){
 const 项=a.选项;
 return <>
 <文 x={110} y={235} w={860} size={38} c={金}>只改周四　/　其余三天不变</文>
 <文 x={102} y={331} w={982} size={94}>平均每天读几分钟？</文>
 <文 x={108} y={507} w={822} size={105} c={薄荷} mono>{a.数据[3]} → {a.新值}</文>
 <文 x={112} y={664} w={900} size={38} c={薄荷}>原来平均每天读 {a.均值} 分钟</文>
 <文 x={113} y={755} w={797} size={43} c={淡}>可以暂停，先选一个答案。</文>
 {项.map((v,i)=><div key={i} style={{...格(1140+60*(1-缓(p,.06*i,.26+.06*i)),241+i*194,624,157),borderBottom:'2px solid '+灰}}>
 <文 x={0} y={40} w={160} size={50} mono c={金}>{'ABC'[i]}</文>
 <文 x={116} y={20} w={446} size={80} mono>{v}</文></div>)}
 <svg style={格(713,499,308,308)} viewBox="0 0 308 308">
  <circle cx="154" cy="154" r="128" stroke={灰} strokeWidth="20" fill="none"/>
  <circle cx="154" cy="154" r="128" stroke={金} strokeWidth="20" strokeLinecap="round" fill="none"
    transform="rotate(-90 154 154)" pathLength="1" strokeDasharray={(1-p)+' 1'}/>
  <circle cx={154+128*Math.sin(-2*Math.PI*p)} cy={154-128*Math.cos(-2*Math.PI*p)} r="16" fill={薄荷}/>
 </svg>
 <文 x={713} y={569} w={308} size={36} c={淡} align="center">思考</文>
 <文 x={713} y={629} w={308} size={68} c={金} align="center" mono>{Math.ceil((1-p)*m.帧数/24)} 秒</文>
 </>
}
