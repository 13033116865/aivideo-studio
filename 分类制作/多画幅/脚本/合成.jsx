import React,{useLayoutEffect,useRef} from 'react';
import {AbsoluteFill,Composition,Sequence,registerRoot,useCurrentFrame,useVideoConfig} from 'remotion';
import {图解,字} from './图解';
import {金,冰,灰,白} from './天体';

const 题=[
  ['同一颗地球，两种季节','相隔半年 · 天体大小与距离未按比例'],
  ['离太阳近就更热吗？','从一月到七月 · 刻度表示月份'],
  ['地轴偏了多少？','相对于垂直轨道面的方向测量'],
  ['六月，北半球向阳','六月至日 · 两地白昼时长'],
  ['正午太阳有多高？','六月至日 · 太阳中心与地平线的夹角'],
  ['同一束光，照多宽？','光束等宽 · 照射时间相同 · 忽略大气'],
  ['白天有多长？','六月至日 · 亮色为白昼 · 当地太阳时'],
  ['十二月，南半球向阳','十二月至日 · 两地白昼时长'],
  ['春分与秋分','理想球面 · 忽略折射与地形 · 亮色为白昼'],
  ['四季为何交替？','地轴方向近似不变 · 日照强弱与昼长改变'],
];
const 天幕=({高,f})=><>
  <defs>
    <radialGradient id="空"><stop stopColor="#143b5f"/><stop offset=".72" stopColor="#081c35"/><stop offset="1" stopColor="#050f21"/></radialGradient>
    <radialGradient id="海" cx=".46" cy=".38" r=".64"><stop stopColor="#50c6cb"/><stop offset=".77" stopColor="#146698"/><stop offset="1" stopColor="#83d8fa"/></radialGradient>
    <radialGradient id="光球"><stop stopColor="#fffce0"/><stop offset=".75" stopColor="#ffdf86"/><stop offset="1" stopColor="#ff9442"/></radialGradient>
    <radialGradient id="晕"><stop stopColor="#fff195" stopOpacity=".8"/><stop offset=".45" stopColor="#f79033" stopOpacity=".37"/><stop offset="1" stopColor="#f77b25" stopOpacity="0"/></radialGradient>
  </defs>
  <rect width={1080} height={高} fill="url(#空)"/>
  {Array.from({length:高>1080?238:135},(_,i)=><circle key={i} cx={(i*789.113+28)%1080} cy={8+(i*i*7.6+114)%(高*.707)} r={i%11?1.22:2.2} fill={冰} opacity={.3+.17*Math.sin(i+f*.066)}/>)}
</>;

function 片段({m,c,竖,高}){
  const f=useCurrentFrame(),p=f/(m.帧数-1),e=c.实验,图=图解[m.构图],节点=useRef(null);
  const [标题,说明]=题[m.序], 顶=竖?160:123, 进=竖?1720:1005;
  useLayoutEffect(()=>{
    const el=节点.current, inverse=el.getCTM().inverse();
    const 测量=[...el.querySelectorAll('text')].map(t=>{
      const b=t.getBBox(),tr=inverse.multiply(t.getCTM());
      const pts=[b.x,b.x+b.width].flatMap(x=>[b.y,b.y+b.height].map(y=>new DOMPoint(x,y).matrixTransform(tr)));
      const xs=pts.map(p=>p.x),ys=pts.map(p=>p.y);
      const x=Math.min(...xs),y=Math.min(...ys),X=Math.max(...xs),Y=Math.max(...ys);
      if(!Number.isFinite(x+y+X+Y)||!b.width||x<79.99||X>1000.01||y<99.99||Y>高-99.99)throw Error('文字越界 '+[m.序,t.textContent,x,y,X,Y]);
      return [t.textContent,...[x,y,X,Y].map(Math.round)];
    });
    for(let i=0;i<测量.length;i++) for(const b of 测量.slice(i+1)){
      const a=测量[i];
      if(Math.min(a[3],b[3])-Math.max(a[1],b[1])>2 && Math.min(a[4],b[4])-Math.max(a[2],b[2])>2)
        throw Error('文字相撞 '+JSON.stringify([a,b]));
    }
    if(el.querySelectorAll('[data-caption] text').length!==2||m.行.join('')!==m.字幕.text) throw Error('字幕布局失配');
    if(f===0||f===m.帧数-1||f===Math.floor(m.帧数/2))
      console.log('排版测量'+JSON.stringify({帧:f+m.首帧,测量}));
  },[f,高,m]);
  return <svg ref={节点} width={1080} height={高} viewBox={`0 0 1080 ${高}`} style={{position:'absolute',inset:0,flexShrink:0,fontFamily:'"PingFang SC","Hiragino Sans GB",sans-serif'}}>
    <天幕 高={高} f={f+m.首帧}/>
    <g transform={`translate(113 ${顶})`} stroke={金} fill="none" strokeWidth={2.4}>
      <circle r="13"/><ellipse rx="28" ry="8" transform="rotate(-26)"/><circle cx="22" cy="-12" r="3" fill={金}/>
    </g>
    <字 x={158} y={顶} s={竖?36:30} c={金} a="start">行星观测室</字>
    <字 x={990} y={顶} s={竖?32:28} c={灰} a="end">内部测试　{String(m.序+1).padStart(2,'0')} / 10</字>
    <path d={`M88 ${顶+(竖?55:36)}H992`} stroke="#476283" strokeWidth={2}/>
    <字 y={竖?316:221} s={竖?86:82} w={700}>{标题}</字>
    <字 y={竖?418:308} s={竖?40:34} w={500} c={灰}>{说明}</字>
    <g transform={`translate(0 ${竖?506:344})`}>
      <图 {...{竖,e,p,行:e.观测[m.节气]}}/>
    </g>
    <rect y={竖?1420:802} width={1080} height={高} fill="#06131c" opacity=".92"/>
    <g data-caption="true">{m.行.map((line,i)=>
      <字 key={i} y={竖?1502+i*94:850+i*82} s={竖?64:55} c={白}>{line}</字>)}</g>
    <rect x={88} y={进} width={904} height={5} rx={2} fill="#354857"/>
    <rect x={88} y={进} width={(m.首帧+f+1)*904/c.总帧} height={5} rx={2} fill={金}/>
    {c.镜头.slice(1).map(s=><rect key={s.序} x={86+s.首帧*904/c.总帧} y={进} width="5" height="5" fill="#06131c"/>)}
  </svg>;
}
const 影片=({配置:c})=>{
  const {height:高}=useVideoConfig();
  return <AbsoluteFill style={{background:'#050f21'}}>{c.镜头.map(m=>
    <Sequence key={m.序} from={m.首帧} name={m.构图} durationInFrames={m.帧数}>
      <片段 {...{m,c,高,竖:高===1920}}/>
    </Sequence>)}</AbsoluteFill>
};
const 主=()=><Composition id="Seasons" component={影片} durationInFrames={1064} width={1080} height={1080} fps={24}
 calculateMetadata={({props})=>({durationInFrames:props.配置.总帧,height:props.配置.高})}/>;
registerRoot(主);
