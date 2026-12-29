import React from 'react';
import {AbsoluteFill} from 'remotion';
const 金='#ffca6c',冰='#7de5fa',白='#fffaeb',灰='#aecbe1',橘='#ff9564',度=Math.PI/180;
const 平=x=>{const y=Math.min(1,Math.max(0,x));return y*y*(3-2*y)};
const 置=(x,y,s)=>({position:'absolute',left:x,top:y,fontSize:s,lineHeight:1.25,whiteSpace:'pre'});
const 文=({x,y,s,c=白,b=600,children,style})=><div style={{...置(x,y,s),color:c,fontWeight:b,...style}}>{children}</div>;
const 日=({x,y,r,p})=><g transform={'translate('+x+','+y+')'}>
 <circle r={r*2.35} fill="url(#晕)"/>
 {[1.12,1.25,1.4].map((k,i)=><circle key={i} r={r*(k+.045*Math.sin(p*5+i))} fill="none" stroke={金} opacity={.42-i*.11} strokeWidth="2"/>)}
 <circle r={r} fill="url(#光球)"/>
 {Array.from({length:70},(_,i)=><path key={i} transform={'rotate('+(360*i/70+7*p)+')'} d={'M0 '+(r+8)+'v'+(i%3===0?24:7)} stroke={金} opacity=".59" strokeWidth="3"/>)}
 </g>;
const 地=({x,y,r,向,角,纬,p,号,标=true})=>{
 const theta=-角*度;
 const 赤=向===-1?角:-角;
 const id='圈'+号;
 return <g transform={'translate('+x+','+y+')'}>
 <defs><clipPath id={id}><circle r={r}/></clipPath></defs>
 <circle r={r+18} fill="#5189d1" opacity=".13"/>
 <g clipPath={'url(#'+id+')'}>
 <circle r={r} fill="url(#海)"/>
 <g transform={'rotate('+(-角)+')'}>
 {Array.from({length:11},(_,i)=><path key={i} d={Array.from({length:61},(_,a)=>{
 const L=((i*180/11+p*48)%180-90)*度,lat=(a*3-90)*度;
 return (a?'L':'M')+(r*Math.cos(lat)*Math.sin(L))+','+(-r*Math.sin(lat))}).join(' ')} fill="none" stroke="#9cf0ff" opacity=".46" strokeWidth={1.6}/>)}
 {[-75,-60,-45,-30,-15,0,15,30,45,60,75].map(a=><line key={a} x1={-r*Math.cos(a*度)} x2={r*Math.cos(a*度)} y1={-r*Math.sin(a*度)} y2={-r*Math.sin(a*度)} stroke={a===0?'#fff2cc':'#a8eafa'} strokeWidth={a===0?3:1.4} opacity={a===0?.95:.44}/>)}
 {[-1,1].map(k=><path key={k} d={'M'+(-r)+','+(-k*r*.91)+'h'+r*2+'v'+(-k*r)+'h'+(-r*2)+'z'} fill="#d7fafc" opacity=".72"/>)}
 </g>
 <rect x={向===-1?0:-r} y={-r} width={r} height={2*r} fill="#041631" opacity=".83"/>
 <line x1="0" y1={-r} x2="0" y2={r} stroke="#e7f9ff" opacity=".44" strokeWidth="2" strokeDasharray="6 8"/>
 {标&&[1,-1].map(k=><g key={k} transform={'rotate('+(-角)+')'}>
 <line x1={-r*Math.cos(纬*度)} x2={r*Math.cos(纬*度)} y1={-k*r*Math.sin(纬*度)} y2={-k*r*Math.sin(纬*度)} stroke={k===1?金:冰} strokeWidth="4.3"/>
 </g>)}
 </g>
 <circle r={r} fill="none" stroke="#92def3" strokeWidth="3"/>
 <g transform={'rotate('+(-角)+')'}>
 <line x1="0" y1={-r-45} x2="0" y2={r+45} stroke={白} strokeWidth="3" strokeDasharray="11 6"/>
 <circle cy={-r} r="7" fill={白}/><text x="-12" y={-r-53} fontSize="27" fill={白}>北</text>
 </g>
 {标&&[1,-1].map(k=>{
 const lat=k*纬*度,X=向*r*Math.cos(lat),Y=-r*Math.sin(lat);
 const xx=X*Math.cos(theta)-Y*Math.sin(theta),yy=X*Math.sin(theta)+Y*Math.cos(theta);
 return <g key={k}><circle cx={xx} cy={yy} r={14+4*Math.sin(p*9)} fill="none" stroke={k===1?金:冰} strokeWidth="2"/><circle cx={xx} cy={yy} r="8" fill={k===1?金:冰}/></g>})}
 </g>
}
const 射线=({x,z,y,p,数=7,距=63})=><g>
 {Array.from({length:数},(_,i)=>{
 const h=y+(i-(数-1)/2)*距,向=Math.sign(z-x);
 return <g key={i}><path d={'M'+x+','+h+'H'+z} stroke={金} opacity=".37" strokeWidth="2"/>
 {[0,1].map(k=>{const t=(p*1.2+k*.5+.12*i)%1,xx=x+(z-x)*t;return <path key={k} d={'M'+(xx-向*34)+','+h+'h'+向*34+'l'+(-向*12)+',-8m'+(向*12)+',8l'+(-向*12)+',8'} stroke={金} strokeWidth="3" fill="none" opacity={.9*Math.sin(t*Math.PI)}/>})}
 </g>})}
 </g>;
const 双球=({e,p})=><svg width="1920" height="923" style={{position:'absolute'}}>
 <日 x={960} y={559} r={104} p={p}/>
 <射线 x={797} z={516} y={559} p={p} 数={5} 距={56}/>
 <射线 x={1123} z={1404} y={559} p={p} 数={5} 距={56}/>
 <地 x={330} y={559} r={168} 向={1} 角={e.倾角} 纬={e.纬度} p={p} 号="冬"/>
 <地 x={1590} y={559} r={168} 向={-1} 角={e.倾角} 纬={e.纬度} p={p} 号="夏"/>
 <text x="330" y="842" textAnchor="middle" fontSize="36" fill={冰}>十二月至日 · 北冬南夏</text>
 <text x="1590" y="842" textAnchor="middle" fontSize="36" fill={金}>六月至日 · 北夏南冬</text>
 </svg>;
const 两地=({e,p,行,高度})=>{
 const 双=[行.北,行.南],x=193,w=621;
 return <>
 {[0,1].map(i=>{
 const h=双[i].高度,l=双[i].昼长,a=h*度,ox=i*842;
 const v=平(p*1.65),色=i===0?金:冰;
 return <div key={i} style={{...置(ox,0,1)}}>
 <文 x={x} y={328} s={37} c={色}>{i?'南':'北'}纬 {e.纬度}°</文>
 <文 x={x} y={372} s={86} c={白} style={{fontFamily:'Avenir Next'}}>{高度?h.toFixed(1)+'°':l.toFixed(1)+' h'}</文>
 {高度?<svg width="943" height="902" style={{position:'absolute'}}>
 <path d={'M'+x+' 785h'+w} stroke={灰} strokeWidth="4"/>
 <path d={'M'+(x+44)+' 785l'+(264*Math.cos(a))+','+(-264*Math.sin(a))} stroke={色} strokeWidth="4"/>
 <path d={'M'+(x+44)+' 785h108A108 108 0 0 0 '+(x+44+108*Math.cos(a))+','+(785-108*Math.sin(a))+'Z'} fill={色} opacity=".2"/>
 <path d={'M'+(x+152)+' 785A108 108 0 0 0 '+(x+44+108*Math.cos(a))+','+(785-108*Math.sin(a))} stroke={色} strokeWidth="4" fill="none"/>
 <日 x={x+44+264*Math.cos(a)} y={785-264*Math.sin(a)} r={24} p={p}/>
 {Array.from({length:5},(_,k)=>{const j=(p*2+k*.2)%1;return <circle key={k} cx={x+44+240*(1-j)*Math.cos(a)} cy={785-240*(1-j)*Math.sin(a)} r="5" fill={白}/>})}
 <text x={x+w} y="764" textAnchor="end" fill={灰} fontSize="30">当地地平线</text>
 </svg>:<>
 <div style={{...置(x,602,2),width:w,height:83,borderRadius:8,background:'#244566',overflow:'hidden'}}> 
 <div style={{position:'absolute',left:w*(.5-l/48),width:w*l/24,height:'100%',background:色}}/>
 <div style={{position:'absolute',left:w*p-5,height:'100%',width:10,background:白,boxShadow:'0 0 20px 7px #fff6'}}/>
 </div>
 <div style={{...置(x+w*p-79,517,34),width:158,height:65,background:Math.abs(p-.5)<l/48?色:'#395775',color:Math.abs(p-.5)<l/48?'#0b1c2c':白,textAlign:'center',fontFamily:'Menlo',fontWeight:600,lineHeight:'65px',borderRadius:13}}>{String(Math.floor(p*24)).padStart(2,'0')}:{String(Math.floor((p*1440)%60)).padStart(2,'0')}</div>
 {[0,6,12,18,24].map(t=><文 key={t} x={x+w*t/24-12} y={709} s={29} c={灰}>{t}</文>)}
 <文 x={x} y={792} s={30} c={色}>亮色为白昼　·　当地太阳时</文>
 </>}
 </div>})}
 </>
}
export const 日照镜=({m,e,p,f})=>{
 const g=m.构图,行=e.观测[m.节气||0],六月=(m.节气||0)===0;
 const 右=六月,地心=右?1260:660,日心=右?363:1557;
 const 二地=g==='高度'||g==='昼长'||g==='二分';
 return <AbsoluteFill style={{background:'radial-gradient(ellipse at 50% 52%,#122f50 0%,#081a31 58%,#050f21)'}}>
 <svg width="1920" height="944" style={{position:'absolute'}}>
 <defs>
 <radialGradient id="海" cx=".46" cy=".38" r=".64"><stop stopColor="#50c6cb"/><stop offset=".77" stopColor="#146698"/><stop offset="1" stopColor="#83d8fa"/></radialGradient>
 <radialGradient id="光球"><stop stopColor="#fffce0"/><stop offset=".75" stopColor="#ffdf86"/><stop offset="1" stopColor="#ff9442"/></radialGradient>
 <radialGradient id="晕"><stop stopColor="#fff195" stopOpacity=".8"/><stop offset=".45" stopColor="#f79033" stopOpacity=".37"/><stop offset="1" stopColor="#f77b25" stopOpacity="0"/></radialGradient>
 </defs>
 {Array.from({length:215},(_,i)=><circle key={i} cx={(i*739.3+53)%1920} cy={131+(i*i*3.91+46)%765} r={i%7===0?2.3:1.45} opacity={.32+.18*Math.sin(i+f*.076)} fill={冰}/>)}
 <path d="M108 124H1812" stroke="#476283" strokeWidth="2"/>
 </svg>
 {g==='距离'?<>
 <文 x={108} y={163} s={64}>离得近，就一定更热吗？</文>
 <文 x={112} y={270} s={33} c={灰}>地球到太阳的距离　·　按当前轨道示意</文>
 <svg style={{position:'absolute'}} width="1920" height="920">
 <path d="M183 566H1737" stroke="#749cb5" strokeWidth="3"/>
 {[0,1,2,3,4,5,6].map(i=><g key={i}><line x1={183+259*i} y1="545" x2={183+259*i} y2="587" stroke={灰} strokeWidth="3"/><text x={183+259*i} y="643" fill={灰} textAnchor="middle" fontSize="33">{i+1} 月</text></g>)}
 <path d={'M183 566h'+1554*p} stroke={金} opacity=".67" strokeWidth="7"/>
 <g transform={'translate('+(183+1554*p)+',566)'}>
 <circle r="38" fill="#132f4f" stroke={金} strokeWidth="4"/>
 <text y="12" textAnchor="middle" fontSize="35" fill={白}>{1+Math.round(6*p)}</text>
 </g>
 <circle cx="183" cy="566" r="19" stroke={金} fill="none" strokeWidth="4"/>
 <circle cx="1737" cy="566" r="19" stroke={冰} fill="none" strokeWidth="4"/>
 </svg>
 <文 x={136} y={425} s={48} c={金}>一月初 · 近日点</文>
 <文 x={1418} y={425} s={48} c={冰}>七月初 · 远日点</文>
 <文 x={142} y={734} s={45}>北冬　南夏</文><文 x={1510} y={734} s={45}>北夏　南冬</文>
 </>:g==='对照'||g==='总结'?<>
 <双球 e={e} p={p}/>
 <文 x={0} y={162} s={72} style={{width:1920,textAlign:'center'}}>{g==='对照'?'南北半球，为什么季节相反？':'半年之后，两个半球交换季节'}</文>
 <文 x={0} y={276} s={33} c={灰} style={{width:1920,textAlign:'center'}}>同一颗地球　·　相隔半年　·　地轴指向近似不变</文>
 </>:g==='光束'?<>
 <文 x={112} y={165} s={66}>同样的光，铺开的面积不同</文>
 <文 x={116} y={271} s={32} c={灰}>相同光束宽度与照射时间　/　不计大气衰减</文>
 {[90,30].map((h,i)=>{
 const cx=514+i*875,w=192/Math.sin(h*度),dx=284/Math.tan(h*度);
 return <svg key={h} width="1920" height="905" style={{position:'absolute'}}>
 <path d={'M'+(cx-w/2)+' 710h'+w+'l'+(-dx)+',-284h'+(-w)+'Z'} fill={金} opacity=".13"/>
 {Array.from({length:7},(_,k)=>{const x=cx-w/2+k*w/6;return <g key={k}><line x1={x} y1={710} x2={x-dx} y2={426} stroke={金} strokeWidth="3" opacity=".7"/><circle cx={x-dx*(1-(p*2)%1)} cy={426+284*((p*2)%1)} fill={白} r="6"/></g>})}
 <path d={'M'+(cx-300)+' 710h600'} stroke={灰} strokeWidth="4"/>
 <path d={'M'+(cx-w/2)+' 710h'+w} stroke={金} strokeWidth="12"/>
 <text x={cx} y="801" fill={白} fontSize="40" textAnchor="middle">太阳高度 {h}°　·　相对宽度 {i+1}</text>
 </svg>})}
 </>:二地?<>
 <文 x={117} y={167} s={66}>{行.节气}　{g==='高度'?'正午太阳有多高？':g==='二分'?'昼夜接近等长':'一天能晒多久？'}</文>
 <文 x={119} y={264} s={29} c={灰}>理想球面模型　/　不计大气折射与地形　/　{g==='高度'?'太阳中心与地平线的夹角':'白昼时数取一位小数'}</文>
 <两地 e={e} p={p} 行={行} 高度={g==='高度'}/>
 </>:<>
 <文 x={108} y={160} s={64}>{g==='倾角'?'地轴偏离轨道面的垂线':行.节气+'　'+(六月?'北半球朝向太阳':'南半球朝向太阳')}</文>
 <svg width="1920" height="940" style={{position:'absolute'}}>
 <射线 x={日心+(右?1:-1)*165} z={地心-(右?1:-1)*239} y={579} p={p}/>
 <日 x={日心} y={579} r={121} p={p}/>
 <地 x={地心} y={579} r={225} 向={右?-1:1} 角={e.倾角} 纬={e.纬度} p={p} 号="地" 标={g!=='倾角'}/>
 {g==='倾角'&&<>
 <path d={'M'+地心+' 259V874'} stroke={金} strokeWidth="3" strokeDasharray="8 6"/>
 <path d={'M'+地心+' 425 A154 154 0 0 0 '+(地心-154*Math.sin(e.倾角*度))+','+(579-154*Math.cos(e.倾角*度))} stroke={金} strokeWidth="6" fill="none"/>
 <text x={地心+22} y="304" fill={金} fontSize="30">轨道面法线</text>
 <text x={地心+26} y="435" fill={金} fontSize="54">{e.倾角}°</text>
 <path d="M237 857H1687" stroke={灰} opacity=".65" strokeWidth="2" strokeDasharray="9 5"/>
 <text x="265" y="841" fontSize="28" fill={灰}>与轨道面平行</text></>}
 </svg>
 {g!=='倾角'&&['北','南'].map((k,i)=><div key={k} style={置(右?1537:108,396+i*196,1)}>
 <文 x={0} y={0} s={34} c={i?冰:金}>{k}纬 {e.纬度}°</文>
 <文 x={0} y={54} s={51}>{行[k].昼长.toFixed(1)} 小时</文></div>)}
 <文 x={右?270:1465} y={758} s={31} c={金}>太阳平行光</文>
 </>}
 </AbsoluteFill>
}
