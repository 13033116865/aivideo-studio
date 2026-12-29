import React from "react";
import {useCurrentFrame, interpolate} from "remotion";
const leaf="#2e6260";
function Pine({x,y,h,col}){
 return <g transform={`translate(${x},${y}) scale(${h/100})`}>
  <path d="M-3 0 L-3 -20 H-24 L-12 -44 H-21 L-9 -67 H-16 L0 -100 L16 -67 H9 L21 -44 H12 L24 -20 H3 V0Z" fill={col}/>
  <path d="M0 -100 L16 -67 H9 L21 -44 H12 L24 -20 H3 V0 H0Z" fill="#0d2a3a" opacity=".18"/>
 </g>
}
function Bird({x,y,s,t}){
 const dy=7*Math.sin(t)
 return <path d={`M ${x-14*s} ${y+dy} q ${10*s} -4 ${14*s} ${5-dy} q ${5*s} ${-9+dy} ${14*s} ${-5+dy}`} fill="none" stroke="#263f48" strokeWidth={2.8*s} strokeLinecap="round"/>
}
export function Field({index:i,local,n}){
 const f=useCurrentFrame(),t=f/24,p=local/Math.max(1,n-1);
 const [from,to]=[[60,31],[31,38],[38,43],[43,65],[65,25],[65,25],[25,56]][i];
 const angle=interpolate((1-Math.cos(p*Math.PI))/2,[0,1],[from,to]);
 const a=angle*Math.PI/180,x=424,y=293,foot=497;
 const sunX=x-222*Math.cos(a),sunY=y-222*Math.sin(a),tip=x+204/Math.tan(a);
 return <svg width="1152" height="648" viewBox="0 0 1152 648" style={{display:'block'}}>
 <defs>
  <linearGradient id="sky" x2="0" y2="1"><stop stopColor="#85cacf"/><stop offset="0.65" stopColor="#ffe5b3"/><stop offset="1" stopColor="#ffbe7a"/></linearGradient>
  <linearGradient id="soil" x2=".3" y2="1"><stop stopColor="#ffdaa0"/><stop offset="1" stopColor="#f7b165"/></linearGradient>
  <radialGradient id="halo"><stop stopColor="#fffbd6"/><stop offset="1" stopColor="#fff8bd" stopOpacity="0"/></radialGradient>
 </defs>
 <rect width="1152" height="648" fill="url(#sky)"/>
 <rect width="1152" height="450" fill="#ff9668" opacity={.34*(65-angle)/40}/>
 <g transform={`translate(${17*t},0)`} fill="#fff7e2" opacity=".55">
  {[-362,14,527,942].map((v,j)=><path key={j} d="M0 0 c8 -13 32 -15 47 -11 15 -38 75 -36 91 -3 31 -9 53 -2 69 14Z" transform={`translate(${v} ${j%2?185:113}) scale(${j%2?.72:1})`}/>)}
 </g>
 <path d="M0 288L84 210 171 278 266 257 400 342 502 313 600 237 640 240 774 112 915 255 991 203 1152 289V459H0Z" fill="#88abaa"/>
 <path d="M774 112L673 298 818 201 894 278 979 326 915 255Z" fill="#679090"/>
 <path d="M697 185L774 112 851 190 790 162 775 187 749 164Z" fill="#ffefd2"/>
 <path d="M0 313Q124 270 311 335T661 322T951 310T1152 300V472H0" fill="#508486"/>
 <g>{Array.from({length:39},(_,j)=><Pine key={j} x={j*31} y={396+15*Math.cos(j)} h={60+33*Math.sin(j*54)} col="#427673"/>)}</g>
 <path d="M0 327Q165 410 427 388T850 399T1152 342V513H0Z" fill="#75aca0"/>
 <path d="M0 381Q133 335 323 406T788 425T1152 373V550H0Z" fill="#386b64"/>
 {[20,65,115,158,1010,1070,1140].map((v,j)=><Pine key={j} x={v} y={444} h={[179,139,191,92,118,198,246][j]} col={j%2?leaf:'#244f50'}/>)}
 <path d="M0 434H1152V648H0Z" fill="url(#soil)"/>
 {Array.from({length:56},(_,j)=><path key={j} d={`M${(j*353)%1152} ${447+(j*83)%200} h${8+j%17}`} stroke="#bc7950" opacity=".32" strokeWidth="3" strokeLinecap="round"/>)}
 {[0,1,2].map(j=><Bird key={j} x={518+183*Math.sin(.22*t)+37*j} y={143+13*Math.cos(t+j)+j*10} s={1-j*.15} t={t*4+j}/>)}
 <g transform={`translate(${sunX} ${sunY})`}>
 <circle r="111" fill="url(#halo)"/>
 {Array.from({length:12},(_,j)=><path key={j} d="M0 -50V-61" stroke="#fff9da" strokeWidth="5" strokeLinecap="round" transform={`rotate(${30*j+t*6})`}/>)}
 <circle r="40" fill="#fff7c0"/><circle r="31" fill="#ffd165"/>
 </g>
 <path d={`M${x} ${y}V${foot}H${tip}Z`} fill="#ffef97" opacity=".30"/>
 <path d={`M${x-12} 484 L${tip} 491 L${tip} 503 L${x-12} 510Z`} fill="#4c3c48"/>
 <path d={`M${x} 496V${y}`} stroke="#6f3733" strokeWidth="26" strokeLinecap="round"/>
 <path d={`M${x-5} 493V${y+3}`} stroke="#d25833" strokeWidth="13" strokeLinecap="round"/>
 {[y+19,y+47].map(v=><rect key={v} x={x-13} y={v} width="26" height="12" fill="#fff3c3"/>)}
 <path d={`M${sunX} ${sunY} L${tip} 497`} stroke="#fffddd" strokeDasharray="17 7" strokeDashoffset={-f*1.6} strokeWidth="5"/>
 <circle cx={x} cy={y} r="7" fill="#fffde6"/>
 <circle cx={tip} cy="497" r="10" fill="#ff633d" stroke="#fff3c8" strokeWidth="4"/>
 <path d={`M424 533v20m0-10H${tip}m0-10v20`} stroke="#673e35" strokeWidth="3" fill="none"/>
 <text x={(tip+x)/2} y="603" fontSize="34" fontWeight="700" textAnchor="middle" fill="#492e29">影长</text>
 <g transform="translate(893 40)">
 <rect width="217" height="112" rx="20" fill="#13373e" opacity=".94"/>
 <text x="108" y="38" textAnchor="middle" fontSize="23" fill="#b6ded6" letterSpacing="4">太阳高度角</text>
 <text x="108" y="91" textAnchor="middle" fontSize="46" fontWeight="700" fill="#ffdc87">{angle.toFixed(1)}°</text></g>
 </svg>
}
