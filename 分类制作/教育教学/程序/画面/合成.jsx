import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,Sequence} from 'remotion';
import {格,文,薄荷,金,淡,深,灰,白,数,图标,字} from './版式';
import {开课} from './开课';
import {实操} from './实操';
import {小测} from './小测';
import {复盘} from './复盘';
function 内容({m,c}){
 const f=useCurrentFrame(),p=f/m.帧数;
 const props={a:c.实验,p,m,i:m.序,标注:c.标注};
 return <AbsoluteFill>
 {['目标','录入','公式','核对','小测','复盘'].map((章,j)=>
 <React.Fragment key={章}><文 x={588+j*135} y={70} w={114} size={30} align="center" c={m.章===章?薄荷:淡}>{章}</文>
 {m.章===章?<div style={{...格(605+j*135,122,80,4),background:薄荷}}/>:null}</React.Fragment>)}
 {m.序===0?<开课 {...props}/>:m.序===7?<小测 {...props}/>:m.序>8?<复盘 {...props}/>:<实操 {...props}/>}
 <文 x={104} y={927} w={1712} size={c.字号} align="center" style={{lineHeight:'78px',letterSpacing:1}}>{m.字幕.text}</文>
 </AbsoluteFill>;
}
function 课程({配置:c}){
 const f=useCurrentFrame();
 return <AbsoluteFill style={{background:深,fontFamily:字,color:白,overflow:'hidden'}}>
 <div style={{...格(0,0,1920,915),background:'radial-gradient(ellipse at 75% 38%,#133f42,transparent 66%),linear-gradient(90deg,#b5e9e805 1px,transparent 1px),linear-gradient(#b5e9e805 1px,transparent 1px)',backgroundSize:'auto,64px 64px,64px 64px'}}/>
 <图标/><文 x={181} y={65} w={410} size={37}>电子表格练习课</文>
 <文 x={1402} y={73} w={413} size={26} align="right" c={淡}>内部原创测试　·　虚构数据</文>
 <div style={{...格(104,147,1712,2),background:灰}}/>
 {c.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数} name={m.标题}><内容 m={m} c={c}/></Sequence>)}
 <div style={{...格(104,1026,1712,5),background:灰}}><div style={{height:5,width:(f+1)*1712/c.总帧,background:薄荷}}/></div>
 </AbsoluteFill>;
}
registerRoot(()=> <Composition id="Reading" component={课程} width={1920} height={1080} fps={24} durationInFrames={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>);
