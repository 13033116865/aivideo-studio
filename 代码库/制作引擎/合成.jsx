import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,Sequence} from 'remotion';
import {格,白,蓝,金,红,数,字,天幕,平滑} from './星空';
import {开场} from './开场';
import {轨道} from './轨道';
import {结尾} from './结尾';

const 分镜=({镜,配置})=>{
 const 帧=useCurrentFrame(),序=镜.序;
 const 进度=Math.min(1,帧/(镜.帧数-1));
 const 比例=镜.起+平滑((进度-.06)/.86)*(镜.止-镜.起);
 return <AbsoluteFill>
 {序<2?<开场 序={序} 进度={进度} 标题={配置.标题}/>:序<5?<轨道 序={序} 比例={比例} 进度={进度} 半径={配置.轨道半径}/>:<结尾 序={序} 进度={进度} 天数={配置.天数} 月相={配置.月相}/>}
 <div style={{...格(0,889,1920,191),background:'linear-gradient(transparent,#020a16e8 45%)'}}/>
 <div style={{...格(108,925,1704,84),fontSize:配置.字号,lineHeight:'84px',textAlign:'center',fontWeight:600,color:'#fffdf6',whiteSpace:'nowrap',textShadow:'0 3px 7px #000',letterSpacing:1}} ref={e=>{if(e && e.scrollWidth>e.clientWidth)throw new Error('字幕越界')}}>{镜.字幕.text}</div>
 </AbsoluteFill>
};
const 影片=({配置})=>{
 const t=useCurrentFrame();
 return <AbsoluteFill style={{background:配置.底色,fontFamily:字,color:白,overflow:'hidden'}}>
 <天幕/>
 {配置.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数} name={'镜头'+(m.序+1)}><分镜 镜={m} 配置={配置}/></Sequence>)}
 <div style={{...格(114,65,745,40),color:蓝,fontSize:26,letterSpacing:4,fontWeight:600,display:'flex',alignItems:'center',gap:20}}>
 <div style={{width:16,height:16,background:金,borderRadius:'50%',boxShadow:'0 0 16px #ffc86988'}}/>天文小实验 <span style={{color:'#7d96ab',letterSpacing:1}}>／</span> 月球与地球</div>
 <div style={{...格(1122,69,680,40),color:'#a9bdce',fontSize:24,textAlign:'right',letterSpacing:2}}>{t>=配置.镜头[7].首帧?'天平动示意  ·  资料 NASA':t>=配置.镜头[6].首帧?'月相示意  ·  北半球视角':'圆轨道示意  ·  大小与距离未按比例'}</div>
 <div style={{...格(112,1022,1696,3),background:'#4d6b872f'}}><div style={{height:3,width:(t+1)*100/配置.总帧+'%',background:'linear-gradient(90deg,#5cb6d3,#99ebdf)'}}/></div>
 </AbsoluteFill>
}
const 根=()=> <Composition id="01" component={影片} durationInFrames={24} width={1920} height={1080} fps={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(根);
