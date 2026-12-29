import React from 'react';
import {AbsoluteFill,Img,staticFile,interpolate} from 'remotion';
const 绿='#d3f677',青='#77e1d2',红='#ffa174',浅='#eef7ec',暗='#0b2025';
const 字体='Menlo, monospace';
const 置=(x,y,s,a={})=>({position:'absolute',left:x,top:y,fontSize:s,whiteSpace:'pre',lineHeight:1.23,...a});
const 文=({x,y,s,k=浅,mono=false,children,w=600,a={}})=><div style={置(x,y,s,{color:k,fontFamily:mono?字体:'inherit',fontWeight:w,...a})}>{children}</div>;
const 框=({x,y,w,h,children,style={}})=><div style={{position:'absolute',left:x,top:y,width:w,height:h,background:'#0c2228',border:'2px solid #426568',borderRadius:25,overflow:'hidden',boxShadow:'0 24px 45px #00101366',...style}}>{children}</div>;
const 滑=(p,a,b)=>{const z=Math.max(0,Math.min(1,(p-a)/(b-a)));return z*z*(3-2*z)};
export const 项目镜=({m,e,p,f})=>{
 const g=m.构图,词=e.输入,词码=e.查询.slice(2).split('&')[0],起=滑(p,0,.19);
 const 小点=(p*1.35)%1;
 return <AbsoluteFill style={{background:'radial-gradient(ellipse at 74% 54%,#173c3e,#0b2127 50%,#07191e 89%)'}}>
 <svg width="1920" height="900" style={{position:'absolute'}}>
 <defs><pattern id="格" width="48" height="48" patternUnits="userSpaceOnUse" x={f*.34} y={-f*.12}><circle cx="2" cy="2" r="1.6" fill="#9ae4cf" opacity=".15"/></pattern></defs>
 <rect y="129" width="1920" height="780" fill="url(#格)"/>
 <path d="M108 126H1812" stroke="#527b7b" strokeWidth="2"/>
 </svg>
 {g==='定位'?<>
 <文 x={106} y={218} s={112} a={{fontFamily:'Helvetica Neue',letterSpacing:-3}}>Requests</文>
 <文 x={111} y={382} s={44} k={青}>Python 的 HTTP 库</文>
 <文 x={111} y={507} s={37} k="#bfd1c9">把查询条件交给参数，<br/>不用手动拼网址。</文>
 <框 x={820} y={232} w={970} h={533} style={{transform:'translateY('+(21-33*p)+'px)'}}> 
 <文 x={58} y={46} s={26} mono k={青}>01   /   INPUT</文>
 <文 x={58} y={112} s={46} mono>{'q = "'+词+'"'}</文>
 <文 x={58} y={190} s={46} mono>page = 2</文>
 <div style={{...置(55,302,2),background:绿,height:3,width:850*滑(p,0,.46)}}/>
 <文 x={58} y={352} s={26} mono k={红}>02   /   QUERY</文>
 <文 x={58} y={415} s={Math.min(48,1300/(e.查询.length+1))} k={绿} mono>{('?'+e.查询).slice(0,Math.ceil(滑(p,0,.46)*(e.查询.length+1)))}</文>
 </框>
 </>:g==='提问'?<>
 <文 x={112} y={231} s={32} mono k={青}>PYTHON   /   HTTP</文>
 <文 x={102} y={300} s={143} a={{fontFamily:'Helvetica Neue',fontWeight:800,letterSpacing:-6}}>Requests</文>
 <文 x={113} y={504} s={62} k={绿}>{'空格去哪儿了？'}</文>
 <文 x={116} y={645} s={34} k="#afcdc5" w={450}>{'一次不用联网的参数实验'}</文>
 <div style={{...置(968,235,50),width:789,height:530,transform:'translateY('+(12*Math.sin(p*4)-14)+'px) rotate(-3deg)'}}>
 <框 x={0} y={0} w={764} h={446} style={{background:'#123238',borderColor:'#4d7877'}}>
 <文 x={54} y={42} s={27} mono k={青}>INPUT   /   q</文>
 <文 x={53} y={101} s={Math.min(76,1000/词.length)} mono>{词}</文>
 <div style={{...置(52,217,1),height:2,width:657,background:'#618584'}}/>
 <文 x={54} y={252} s={27} mono k={红}>QUERY</文>
 <文 x={53} y={302} s={Math.min(72,975/词码.length)} k={绿} mono a={{opacity:.5+.5*滑(p,.1,.45)}}>{词码}</文>
 </框>
 <div style={{...置(624,159,76),width:112,height:112,lineHeight:'106px',color:暗,textAlign:'center',fontWeight:800,background:绿,borderRadius:65,transform:'rotate('+(90*滑(p,.03,.85))+'deg)'}}>+</div>
 </div>
 </>:g==='多值'?<>
 <文 x={112} y={167} s={65}>同名的键，保留两次</文>
 <框 x={112} y={298} w={1696} h={532} style={{transform:'scale('+(0.971+.046*p)+')'}}> 
 <文 x={70} y={56} s={30} k={青} mono>INPUT   /   params</文>
 <文 x={70} y={120} s={37} mono>{'[("tag", "red fox"), ("tag", "春"), ("page", 2), ("skip", None)]'}</文>
 <文 x={70} y={260} s={30} k={青} mono>RESULT   /   path_url</文>
 <文 x={70} y={330} s={49} mono k={绿}>{e.多值结果}</文>
 <div style={{position:'absolute',width:1440*p,left:70,top:428,height:4,background:绿}}/>
 </框></>:g==='代码'||g==='准备'?<>
 <文 x={112} y={165} s={64}>{g==='代码'?'参数，交给字典':'执行到 prepare() 为止'}</文>
 <框 x={112} y={302} w={1696} h={530} style={{transform:'scale('+(0.973+.042*p)+')',transformOrigin:g==='代码'?'18% 40%':'31% 81%'}}> 
 <文 x={50} y={30} s={28} k={青} mono>演示.py　 /　 核心步骤节选</文>
 {['参 = {"q": "'+词+'", "page": 2}', '申请 = requests.Request(', '    "GET", "https://example.invalid/find",', '    params=参)', '就绪 = 申请.prepare()', 'print(就绪.method, 就绪.path_url)'].map((行,i)=>{
 const 活=g==='代码'?i===0||i===3:i===4||i===5;
 return <div key={i} style={{...置(0,97+i*66,42),width:1696,height:64,background:活?'#1e4140':'transparent',borderLeft:'6px solid '+(活?绿:'transparent')}}>
 <文 x={46} y={7} s={32} mono k="#6b9391">{String(i+1).padStart(2,'0')}</文>
 <文 x={130} y={3} s={42} mono k={活?绿:'#c9dddc'}>{活?行.slice(0,Math.ceil(行.length*滑(p,0,.34))):行}</文>
 </div>})}
 <div style={{...置(1460,96,22),width:3,height:391,background:'#396062'}}><div style={{position:'absolute',top:325*滑(p,0,1),width:3,height:65,background:绿}}/></div>
 <文 x={1500} y={230} s={38} k={红}>{g==='代码'?'输入':'准备'}</文>
 <文 x={1500} y={282} s={32} mono k={青}>{g==='代码'?'dict':'GET'}</文>
 </框>
 </>:g==='终端'?<>
 <文 x={110} y={171} s={66}>看看实际输出</文>
 <文 x={1283} y={202} s={30} k={青}>本地实验页截图　·　标准输出</文>
 <框 x={135} y={327} w={1650} h={518} style={{transform:'scale('+(0.975+.025*p)+')'}}>
 <Img src={staticFile('本地实验.png')} style={{width:'100%',height:'100%'}}/>
 </框>
 </>:g==='转换'?<>
 <文 x={108} y={174} s={66}>网址里的两个符号</文>
 <文 x={114} y={299} s={33} k={青}>查询字符串　 /　 实测截取</文>
 <div style={{...置(110,388,Math.min(97,2640/(e.查询.length+1))),fontFamily:字体,fontWeight:600,transform:'scale('+(0.969+.049*p)+')',transformOrigin:'0 50%'}}> 
 <span style={{color:红}}>?</span>q={词.split(' ')[0]}<span style={{color:暗,background:绿}}>+</span>{词.split(' ')[1]}<span style={{color:红}}>&amp;</span>page=2</div>
 {[['+','这个空格编码为加号',绿],['&','分隔两组参数',红]].map(([k,v,颜],i)=><div key={k} style={{...置(116+i*887,617,55),transform:'translateY('+(15*(1-滑(p,i*.22,.52+i*.22)))+'px)'}}>
 <div style={{...置(0,0,92),width:121,height:121,textAlign:'center',borderRadius:65,color:暗,background:颜,fontFamily:字体,fontWeight:800}}>{k}</div>
 <文 x={160} y={23} s={48}>{v}</文>
 </div>)}
 </>:g==='边界'?<>
 <文 x={106} y={180} s={66}>这一步，停在本机</文>
 <框 x={113} y={318} w={1690} h={484} style={{transform:'scale('+(0.953+.055*p)+')',transformOrigin:'50% 55%'}}> 
 <文 x={70} y={52} s={33} mono k={青}>LOCAL   /   PreparedRequest</文>
 <文 x={70} y={159} s={Math.min(65,2330/e.终端[1].length)} k={绿} mono>{e.终端[1]}</文>
 <div style={{...置(70,300,1),width:1533,height:2,background:'#436063'}}/>
 <文 x={70} y={357} s={45}>准备完毕</文>
 <文 x={630} y={357} s={45} k={红}>发送次数　0</文>
 <文 x={1240} y={357} s={45} k={青}>无响应数据</文>
 <div style={{...置(70,298,1),height:5,width:540*滑(p,0,.74),background:绿}}/>
 </框>
 </>:<>
 <div style={{...置(0,0,1),width:1920,height:887,transform:'translateX('+(18-36*p)+'px)'}}><文 x={111} y={183} s={65}>{g==='流程'?'从参数到请求对象':'准备完成，还没联网'}</文>
 <文 x={114} y={292} s={32} k={青} mono>requests.Request   /   prepare()</文>
 <svg width="1920" height="900" style={{position:'absolute'}}>
 <path d="M230 530H1660" stroke="#46726c" strokeWidth="6" strokeDasharray="9 14"/>
 <path d="M230 530H1150" stroke={绿} strokeWidth="6" pathLength="1" strokeDasharray={滑(p,0,.83)+' 1'}/>
 <circle cx={260+870*小点} cy={530} r="13" fill={绿}/>
 </svg>
 {['dict','Request','PreparedRequest','send()'].map((v,i)=><框 key={v} x={[110,527,951,1516][i]} y={429} w={[300,307,440,286][i]} h={202} style={{background:i===3?'#271f23':暗,borderColor:i===3?红:i===2?绿:'#588581',borderStyle:i===3?'dashed':'solid'}}>
 <文 x={30} y={30} s={28} k={i===3?红:青}>0{i+1}　{['参数','构造','准备好','未执行'][i]}</文>
 <文 x={28} y={101} s={i===2?40:44} k={i===3?红:i===2?绿:浅} mono>{v}</文>
 </框>)}
 <文 x={114} y={728} s={42} k={绿} mono>{e.终端[1]}</文>
 <div style={{...置(109+Math.min(840,840*p/.8),656,25),width:280,height:13,background:绿,borderRadius:8,boxShadow:'0 0 20px #d3f67755'}}/></div>
 </>}
 </AbsoluteFill>
};
