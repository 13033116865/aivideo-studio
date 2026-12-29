import React from 'react';
import {字,图,线,层,标题,进,纸,橙,绿,灰,墨} from './排版';
export function 海湾({m,p,c}){
 const k=m.构图,u=进(p,.12,.64);
 if(k==='悬念'){
  const crop=进(p,.12,.62)*220;
  return <>
   <字 x={117} y={263} w={680} size={47} color={绿} mono>ImageOps.fit</字>
   <字 x={106} y={352} w={720} size={116} weight={800}>灯塔去</字>
   <字 x={106} y={496} w={710} size={116} weight={800} color={橙}>哪了？</字>
   <线 x={120} y={710} w={90+250*p} color={橙} h={7}/>
   <层 x={890} y={285} w={880} h={440} style={{boxShadow:'0 26px 48px #02141b88'}}>
    <图 name="海湾" x={0} y={0} w={880} h={440}/>
    {[0,1].map(i=><层 key={i} x={i?880-crop:0} y={0} w={crop} h={440} style={{background:'#102936dd'}}/>)}
    <层 x={crop-4} y={-4} w={880-2*crop+8} h={448} style={{border:'4px solid '+纸,boxSizing:'border-box'}}/>
    <字 x={0} y={467} w={880} size={33} center mono color={灰}>{p<.34?'1200 × 600':'1 : 1'}</字>
   </层>
  </>;
 }
 if(k==='原图'||k==='取景'){
  const crop=k==='取景',x=380,y=262,w=1160,h=580,v=进(p,0,.41);
  return <>
   <字 x={115} y={134} w={1690} size={62} center>{crop?'居中裁切，画面两侧发生了什么？':'1200 × 600   →   480 × 480'}</字>
   <层 x={x} y={y} w={w} h={h} style={{boxShadow:'0 20px 40px #03182188'}}>
    <图 name="海湾" x={0} y={0} w={w} h={h}/>
    {crop?<>{[0,1].map(i=><层 key={i} x={i?w-290*v:0} y={0} w={290*v} h={h} style={{background:'#161c2dba',borderRight:i?'none':'4px dashed '+纸,borderLeft:i?'4px dashed '+纸:'none',boxSizing:'border-box'}}/>)}
       {[0,1].map(i=><字 key={i} x={i?870:0} y={243} w={290} size={56} center color={纸} mono style={{opacity:v}}>−300</字>)}
       <层 x={460} y={471} w={240} h={75} style={{background:墨,opacity:v}}><字 x={0} y={8} w={240} size={45} mono center>600 px</字></层>
       <线 x={295} y={557} w={570*进(p,.38,.89)} h={7} color={纸}/>
    </>:<>{[148,1023].map((x,i)=><层 key={i} x={x-114} y={(i?204:165)-114} w={228} h={228} style={{borderRadius:'50%',border:'4px dashed '+纸,transform:'scale('+(1+.05*Math.sin(p*11)) +')',opacity:进(p,.1+i*.18,.33+i*.18)}}/>)}</>}
   </层>
  </>;
 }
 if(k==='等比'||k==='补齐'){
  const pad=k==='补齐',v=pad?1:进(p,.14,.79),W=1000-440*v,H=W/2;
  return <>
   <字 x={113} y={236} w={610} size={43} color={绿} mono>{pad?'02   /   pad':'01   /   contain'}</字>
   <字 x={107} y={324} w={675} size={93}>{m.标题}</字>
   <字 x={114} y={493} w={670} size={54} color={橙} mono>{pad?'(480 − 240) ÷ 2':'1200 × 600'}</字>
   <字 x={114} y={590} w={670} size={58} color={纸} mono>{pad?'= 120 px':'→ 480 × 240'}</字>
   <层 x={1000} y={216} w={560} h={560} style={{boxSizing:'border-box',outline:'3px dashed #79968f'}}/>
   {pad&&[0,1].map(i=><层 key={i} x={1000} y={i?636:356-140*u} w={560} h={140*u} style={{background:'#ffe7b2'}}/>)}
   <图 name={pad?'缩放':'海湾'} x={1280-W/2} y={496-H/2} w={W} h={H}/>
   {pad&&[0,1].map(i=><字 key={i} x={1000} y={i?682:260} w={560} size={41} center color={墨} mono style={{opacity:进(p,.42,.76)}}>120 px</字>)}
   <线 x={1000} y={812} w={560*p} h={5}/>
  </>;
 }
 if(k==='代码'){
   return <><标题 a={m.标题} b="Pillow 12.3.0" p={p}/>
   <字 x={125} y={335} w={1120} size={39} mono color={灰}>size = (480, 480)</字>
   <字 x={125} y={438} w={1120} size={40} mono color={p<.47?橙:纸}>fit = ImageOps.fit(src, size)</字>
   <字 x={125} y={552} w={1120} size={40} mono color={p>=.47?绿:纸}>pad = ImageOps.pad(src, size,</字>
   <字 x={125} y={612} w={1120} size={40} mono color={p>=.47?绿:纸}>{'                   color="#ffe7b2")'}</字>
   <线 x={99} y={430+116*进(p,.4,.5)} w={7} h={68+53*进(p,.4,.5)} color={p<.47?橙:绿}/>
   <字 x={125} y={766} w={1070} size={36} color={灰}>自编示例　·　src 为自绘原图</字>
   <图 name="裁切" x={1280} y={310} w={488} h={488}/>
   <图 name="补边" x={1280} y={310} w={488} h={488} style={{clipPath:'inset(0 '+100*(1-进(p,.42,.61))+'% 0 0)'}}/>
   </>;
 }
 if(k==='选择')return <>
   <字 x={110} y={119} w={1700} size={70} center>画面铺满，还是内容完整？</字>
   {[['裁切','fit   /   铺满画框',橙],['补边','pad   /   保留两边',绿]].map(([name,label,color],i)=>{
    const x=354+i*720;
    return <层 key={i} x={x} y={248} w={490} h={620}>
     <图 name={name} x={0} y={0} w={490} h={490} style={{outline:'5px solid '+((p<.43)===!!i?color:'#203f49')}}/>
     <字 x={-88} y={523} w={666} size={47} center color={color}>{label}</字>
     <线 x={0} y={503} w={490*(i?进(p,0,.42):进(p,.46,.98))} color={color} h={5}/>
    </层>
   })}
 </>;
 return null;
}
