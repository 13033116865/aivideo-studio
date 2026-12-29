import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,interpolate} from 'remotion';
import {Field} from './日影';
const b=([left,top,width,height])=>({position:'absolute',left,top,width,height});
const fit=el=>{if(el && (el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+2))throw Error('文字超出安全区')};
function Lesson({配置:c}){
 const f=useCurrentFrame(),i=c.镜头.findIndex(m=>f<m.首帧+m.帧数),m=c.镜头[i];
 const a=m.文案.indexOf(m.重点),fr=f-m.首帧,R=c.布局;
 const gold='#ffcd73',ink='#112937',white='#fff4d7',teal='#91dbcd';
 const heads=['一根木杆，两种影长','固定高度，保持直立','从杆顶，找到影子末端','太阳高，影子短','光线放低，影子伸长','换个角度，读读刻度','关键在阳光的角度'];
 return <AbsoluteFill style={{fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif',background:'radial-gradient(ellipse at 76% 32%,#244e55,#0e2734 64%,#0b1a2a)',color:white}}>
 <div style={{...b([96,54,18,72]),borderRadius:9,background:gold}}/>
 <div ref={fit} style={{...b([137,40,1110,104]),fontSize:c.演练?65:43,whiteSpace:'nowrap',lineHeight:'102px',fontWeight:700,letterSpacing:1}}>
 {c.演练?heads[i]:c.主题}</div>
 <div ref={fit} style={{...b([1240,59,576,66]),whiteSpace:'nowrap',textAlign:'right',fontSize:27,lineHeight:'66px',letterSpacing:2,color:teal}}>
 {c.演练?'内部演练 · 非真人':'本机私用  ·  未发布'}　<b style={{color:gold}}>{String(i+1).padStart(2,'0')}</b> / {String(c.镜头.length).padStart(2,'0')}</div>
 <div style={{...b(R.主画面),background:ink,boxShadow:'0 0 0 3px #96c2b9, 0 20px 56px #08121b70',overflow:'hidden'}}>
 {c.演练&&!m.补镜?<Field index={i} local={fr} n={m.帧数}/>:null}
 </div>
 <div style={{...b(R.讲师),overflow:'hidden',background:'linear-gradient(166deg,#26595e,#1d3e52)',boxShadow:'0 0 0 3px #548585'}}>
 <svg width={480} height={640}>
 <circle cx={237} cy={284} r={210+4*Math.sin(f/30)} fill="#427576"/>
 {[1,2,3,4].map(j=><circle key={j} cx={238} cy={291} r={200+j*24+6*Math.sin(f/30)} fill="none" stroke="#fff" opacity=".12" strokeWidth={2}/>)}
 </svg></div>
 <div style={{...b([R.讲师[0],839,480,49]),fontSize:25,letterSpacing:4,textAlign:'center',color:teal}}>
 {c.演练?'小狐老师　 /　光影实验室':'主讲画面　 /　本人私用'}</div>
 <div style={{...b([R.主画面[0],838,1152,48]),color:'#99bcb9',fontSize:25,letterSpacing:2}}>
 {m.补镜?'补充镜头   /   特写':c.演练?'几何示意   /   平行光 · 水平地面':'主画面'} </div>
 <div ref={fit} style={{...b(R.字幕),whiteSpace:'nowrap',textAlign:'center',fontWeight:650,fontSize:53,lineHeight:'104px'}}>
 {m.文案.slice(0,a)}<span style={{color:gold,borderBottom:'4px solid #ff995c',paddingBottom:3,opacity:interpolate(fr,[0,6],[.86,1],{extrapolateRight:'clamp'})}}>{m.重点}</span>{m.文案.slice(a+m.重点.length)}
 </div>
 <div style={{...b([100,1027,1720,5]),background:'#375464'}}><div style={{height:5,width:1720*(f+1)/c.总帧,background:gold}}/>
 {c.镜头.slice(1).map(v=><div key={v.序} style={{...b([1720*v.首帧/c.总帧,0,6,5]),background:ink}}/>)}</div>
 </AbsoluteFill>
}
const Root=()=> <Composition component={Lesson} id="classroom" fps={24} width={1920} height={1080} durationInFrames={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(Root);
