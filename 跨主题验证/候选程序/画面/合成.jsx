import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,Sequence,interpolate} from 'remotion';
import {项目镜} from './项目镜';
import {日照镜} from './日照镜';
const 镜头=({m,c})=>{
 const f=useCurrentFrame(),p=f/(m.帧数-1),工程=c.模板==='参数实验';
 const fade=interpolate(f,[0,5,m.帧数-5,m.帧数-1],[.84,1,1,.92],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 return <AbsoluteFill style={{opacity:fade}}>
 {工程?<项目镜 m={m} e={c.实验} p={p} f={f}/>:<日照镜 m={m} e={c.实验} p={p} f={f}/>}
 <div style={{position:'absolute',left:0,bottom:0,width:1920,height:186,background:'linear-gradient(transparent,#06131cf5 37%)'}}/>
 <div ref={el=>{if(el && el.scrollWidth>el.clientWidth)throw Error('字幕溢出')}} style={{position:'absolute',top:925,left:108,width:1704,fontSize:c.字号,fontWeight:600,lineHeight:'84px',textAlign:'center',whiteSpace:'nowrap',letterSpacing:1,color:'#fffdf6',textShadow:'0 2px 8px #000'}}>{m.字幕.text}</div>
 </AbsoluteFill>
}
const 影片=({配置:c})=>{
 const f=useCurrentFrame(),工程=c.模板==='参数实验',accent=工程?'#d7fa78':'#ffc86a';
 const i=c.镜头.findIndex(x=>f<x.首帧+x.帧数);
 return <AbsoluteFill style={{color:'#f4f4ed',fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif',background:c.底色}}>
 {c.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数} name={m.构图}><镜头 m={m} c={c}/></Sequence>)}
 <div style={{position:'absolute',top:59,left:108,right:108,display:'flex',justifyContent:'space-between',alignItems:'center',fontSize:27,letterSpacing:2,fontWeight:550,color:工程?'#9fbeb9':'#abcdde'}}>
 <span><b style={{color:accent,letterSpacing:4,marginRight:25}}>{工程?'开放源码实验室':'行星观测室'}</b>{工程?c.实验.项目+'   /   '+c.实验.版本:'地球  /  太阳与季节'}</span>
 <span>{工程?'离线实验   ·   未发出请求':'几何示意   ·   尺寸与距离未按比例'}　 <b style={{color:accent}}>{String(i+1).padStart(2,'0')}</b> / {String(c.镜头.length).padStart(2,'0')}</span>
 </div>
 <div style={{position:'absolute',left:108,right:108,bottom:48,height:4,background:'#ffffff20'}}><div style={{height:'100%',background:accent,width:(f+1)*100/c.总帧+'%'}}/>{c.镜头.slice(1).map(m=><i key={m.首帧} style={{position:'absolute',left:m.首帧*100/c.总帧+'%',top:0,width:6,height:4,background:'#06131c'}}/>)}</div>
 </AbsoluteFill>
}
const 主=()=> <Composition id="01" component={影片} durationInFrames={24} width={1920} height={1080} fps={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(主);
