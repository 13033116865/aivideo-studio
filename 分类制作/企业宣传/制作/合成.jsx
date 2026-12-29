import React from 'react';
import {AbsoluteFill,Composition,registerRoot,Sequence,useCurrentFrame} from 'remotion';
import {格,画,缓} from './镜头/共用';
import {开场} from './镜头/开场';
import {全景} from './镜头/全景';
import {操作} from './镜头/操作';
import {特写} from './镜头/特写';
import {展陈} from './镜头/展陈';
import {落版} from './镜头/落版';
const 分镜=({镜,轴})=>{
 const 帧=useCurrentFrame(),进=帧/(镜.帧数-1),牌=轴.品牌;
 const 内=轴.性质==='内部演练',景=({开场,全景,操作,特写,展陈,落版})[镜.类型];
 const 图=镜.取图.map(i=>轴.文件[i]);
 return <AbsoluteFill>
   <div style={{...格(0,0,1920,910),overflow:'hidden',background:牌.纸色}}>
    <景 {...{图,牌,内,进,帧,镜}}/>
    {['展陈','全景'].includes(镜.类型)&&帧<11&&[0,1].map(i=><div key={i} style={{...格(-415+2360*缓(帧,0,11)-i*83,0,130,910),background:i?牌.主色:牌.点色,transform:'skewX(-19deg)'}}/>)}
   </div>
   <画 名={'字带'+镜.序+'.png'} 样={格(152,922,1616,88)}/>
   <div style={{...格(0,1044,1920,4),background:'#32484a'}}>
    <div style={{width:1920*(镜.首帧+帧+1)/轴.总帧,height:4,background:牌.点色}}/>
   </div>
   <div style={{...格(1548,34,300,48),display:'flex',alignItems:'center',justifyContent:'center',color:'#fff6e6',background:'#10262dea',fontSize:24,letterSpacing:3,fontWeight:600}}>{内?'虚构品牌 · 内部演练':'本人私用 · 禁止外发'}</div>
 </AbsoluteFill>;
};
const 片=({轴})=><AbsoluteFill style={{background:'#10262d',fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif'}}>
 {轴.镜头.map(镜=><Sequence key={镜.序} name={镜.类型} from={镜.首帧} durationInFrames={镜.帧数}><分镜 轴={轴} 镜={镜}/></Sequence>)}
</AbsoluteFill>;
registerRoot(()=> <Composition id="Film" component={片} durationInFrames={24} fps={24} width={1920} height={1080} calculateMetadata={({props})=>({durationInFrames:props.轴.总帧})}/>);
