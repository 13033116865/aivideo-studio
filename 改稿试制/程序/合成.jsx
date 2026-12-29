import React,{useLayoutEffect,useRef} from 'react';
import {AbsoluteFill,Composition,Sequence,registerRoot,useCurrentFrame,interpolate} from 'remotion';
import {日照镜} from '../../跨主题验证/候选程序/画面/日照镜';

// 依照原图的 1920 坐标系，逐帧标出当前月份、量角过程与等宽光束的移动。
function 演示({m,e,p}){
 const g=m.构图;
 if(!['距离','高度','光束'].includes(g))return null;
 const gold='#ffcb72',blue='#79e3ff';
 return <svg width="1920" height="920" style={{position:'absolute',pointerEvents:'none'}}>
  {g==='距离'&&<g transform={'translate('+(183+1554*p)+' 566)'}>
    <circle r="64" stroke={gold} opacity=".19" strokeWidth="49" fill="none"/>
    <circle r="74" stroke={gold} opacity=".76" strokeWidth="2.5" fill="none"/>
    <path d="M-8 -89h16L0 -79z" fill={gold}/>
  </g>}
  {g==='高度'&&['北','南'].map((k,i)=>{
    const angle=e.观测[m.节气][k].高度*Math.PI/180,col=i?blue:gold;
    const a=angle*p,dx=216*Math.cos(a),dy=-216*Math.sin(a);
    return <g key={k} transform={'translate('+(237+i*842)+' 785)'}>
      <path d={'M0 0H216A216 216 0 0 0 '+dx+' '+dy+'Z'} fill={col} opacity=".23"/>
      <path d={'M0 0L'+dx+' '+dy} stroke={col} strokeWidth="5" opacity=".85"/>
      <path d={'M216 0A216 216 0 0 0 '+dx+' '+dy} fill="none" stroke={col} strokeWidth="6"/>
      <circle cx={dx} cy={dy} r="9" fill="#fff8dd"/>
    </g>})}
  {g==='光束'&&[90,30].map((h,i)=>{
    const a=h*Math.PI/180,w=192/Math.sin(a),dx=284/Math.tan(a),cx=514+i*875;
    const t=(2*p)%1,head=t,tail=Math.max(0,t-.23);
    const x=u=>cx-w/2-dx*(1-u),y=u=>426+284*u;
    return <g key={h}>
      <path d={'M'+x(tail)+' '+y(tail)+'h'+w+'L'+(x(head)+w)+' '+y(head)+'h'+(-w)+'Z'}
        fill={gold} opacity={(i?.24:.38)*Math.min(1,(1-t)*10)}/>
      <path d={'M'+x(head)+' '+y(head)+'h'+w} stroke="#fff5ce" strokeWidth="3" opacity=".8"/>
    </g>})}
 </svg>;
}
function 镜头({m,c}){
 const f=useCurrentFrame(),p=f/(m.帧数-1),ref=useRef(null);
 const fade=interpolate(f,[0,5,m.帧数-5,m.帧数-1],[.84,1,1,.92],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 useLayoutEffect(()=>{
   const el=ref.current,txt=el.firstElementChild,box=txt.getBoundingClientRect(),w=el.getBoundingClientRect().width;
   const width=box.width*1704/w;
   if(!Number.isFinite(width)||width>1704||width<1||el.scrollWidth>el.clientWidth||el.scrollHeight>84||txt.textContent!==m.字幕.text)
     throw Error('字幕超出安全区');
   if([0,Math.floor(m.帧数/2),m.帧数-1].includes(f))
     console.log('版面'+JSON.stringify({帧:f+m.首帧,镜:m.序+1,宽:Math.ceil(width),左:Math.floor(960-width/2),顶:925,底:1009,行数:1}));
 },[m,f]);
 return <AbsoluteFill style={{opacity:fade}}>
   <日照镜 m={m} e={c.实验} p={p} f={f}/>
   <演示 m={m} e={c.实验} p={p}/>
   <div style={{position:'absolute',left:0,bottom:0,width:1920,height:186,background:'linear-gradient(transparent,#06131cf5 37%)'}}/>
   <div ref={ref} style={{position:'absolute',top:925,left:108,width:1704,fontSize:c.字号,fontWeight:600,lineHeight:'84px',height:84,textAlign:'center',whiteSpace:'pre',letterSpacing:1,color:'#fffdf6',textShadow:'0 2px 8px #000'}}>
     <span>{m.字幕.text}</span>
   </div>
 </AbsoluteFill>
}
function 影片({配置:c}){
 const f=useCurrentFrame(),i=c.镜头.findIndex(m=>f<m.首帧+m.帧数);
 return <AbsoluteFill style={{color:'#f4f4ed',fontFamily:'PingFang SC, Hiragino Sans GB, sans-serif',background:c.底色}}>
  {c.镜头.map(m=><Sequence key={m.序} from={m.首帧} durationInFrames={m.帧数} name={m.构图}><镜头 m={m} c={c}/></Sequence>)}
  <div style={{position:'absolute',top:59,left:108,right:108,display:'flex',justifyContent:'space-between',alignItems:'center',fontSize:27,letterSpacing:2,fontWeight:550,color:'#abcdde'}}>
    <span><b style={{color:'#ffc86a',letterSpacing:4,marginRight:25}}>行星观测室</b>四季　/　内部审片版　·　改稿待核</span>
    <span>几何示意　·　尺寸与距离未按比例　　 <b style={{color:'#ffc86a'}}>{String(i+1).padStart(2,'0')}</b> / 10</span>
  </div>
  <div style={{position:'absolute',left:108,right:108,bottom:48,height:4,background:'#ffffff20'}}>
   <div style={{height:'100%',background:'#ffc86a',width:(f+1)*100/c.总帧+'%'}}/>
   {c.镜头.slice(1).map(m=><i key={m.首帧} style={{position:'absolute',left:m.首帧*100/c.总帧+'%',top:0,width:6,height:4,background:'#06131c'}}/>)}
  </div>
 </AbsoluteFill>
}
const 主=()=> <Composition id="SeasonDraft" component={影片} durationInFrames={24} width={1920} height={1080} fps={24} calculateMetadata={({props})=>({durationInFrames:props.配置.总帧})}/>;
registerRoot(主);
