import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,interpolate,Easing} from 'remotion';
const pink='#FF4FA3',white='#F5EAF3';
const m=(f:number,a:number,b:number,x=0,y=1)=>interpolate(f,[a,b],[x,y],{extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.2,.8,.2,1)});
const Line=({d,f,start=0,color=white}:{d:string,f:number,start?:number,color?:string})=><path d={d} fill="none" stroke={color} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" pathLength="1" strokeDasharray="1" strokeDashoffset={1-m(f,start,start+25)} filter="url(#glow)"/>;
const Card=({x,y,w=270,title,value,active=false,opacity=1}:{x:number,y:number,w?:number,title:string,value:string,active?:boolean,opacity?:number})=><g opacity={opacity} transform={`translate(${x},${y})`}><rect width={w} height="144" rx="10" fill={active?'#35152C':'#171824'} stroke={active?pink:'#75526A'} strokeWidth="2"/><path d={`M0 32 V10 Q0 0 10 0 H40 M${w-40} 144 H${w-10} Q${w} 144 ${w} 134 V112`} stroke={pink} strokeWidth="3" fill="none" filter="url(#glow)"/><text x="22" y="43" fontSize="26" fontWeight="700" fill="#EEDBE8">{title}</text><text x="22" y="104" fontSize="37" fontWeight="700">{value}</text></g>;
const Token=({f}:{f:number})=><>
<g opacity={1-m(f,65,85)}><rect x="480" y="395" width="960" height="130" rx="12" fill="#171824" stroke="#75526A"/><text x="960" y="478" textAnchor="middle" fontSize="48" fontWeight="700">一段文字，先按规则切分</text></g>
{['完整的词','词的一部分','其他片段'].map((v,i)=><g key={v} opacity={m(f,70+i*12,90+i*12)} transform={`translate(0,${m(f,70+i*12,95+i*12,30,0)})`}><Card x={420+i*380} y={405} w={320} title={`片段 ${String.fromCharCode(65+i)}`} value={v} active={i===1}/><Line f={f} start={135+i*10} d={`M${580+i*380} 570 V625 l-12 -15 m12 15 l12 -15`} color={pink}/><g opacity={m(f,160+i*12,180+i*12)}><text x={580+i*380} y="683" textAnchor="middle" fontSize="35" fontWeight="700" fill={pink}>对应编号 {String.fromCharCode(65+i)}</text></g></g>)}
<g opacity={m(f,205,225)}><text x="960" y="787" textAnchor="middle" fontSize="46" fontWeight="800">Token ≠ 汉字数</text><text x="960" y="839" textAnchor="middle" fontSize="25" fill="#D5BDCF">流程示意，非某个分词器的实际切分结果</text></g>
</>;
const Capacity=({f}:{f:number})=>{const right=m(f,65,115,1010,1710);return <>
<Line f={f} d={`M220 684 H${right-60} L${right} 730 H170 Z M200 730 V827 M${right-25} 730 V827`}/>
<Card x={250} y={495} w={260} title="人数" value="6 个人"/><Card x={550} y={495} w={260} title="当前预算" value="500 元" active/>
<g opacity={m(f,72,100)*(1-m(f,175,195))}><text x="960" y="389" textAnchor="middle" fontSize="36" fontWeight="700" fill={pink}>容量扩大 · 更多资料进入</text><Line f={f} start={75} d="M850 420 H1600 l-22 -14 m22 14 l-22 14" color={pink}/></g>
<Card x={860} y={m(f,125,150,455,495)} w={260} title="旧预算" value="300 元" opacity={m(f,125,145)}/>
<Card x={1165} y={m(f,145,170,455,495)} w={260} title="上周人数" value="10 个人" opacity={m(f,145,165)}/>
<g opacity={m(f,180,205)}><path d="M550 482 V461 H1120 V482" fill="none" stroke={pink} strokeWidth="3"/><text x="835" y="446" textAnchor="middle" fontSize="32" fontWeight="800" fill={pink}>两个版本，哪个算数？</text></g>
<text x="960" y="799" textAnchor="middle" fontSize="36" fontWeight="700" opacity={m(f,225,245)}>窗口管容量，整理仍然要做。</text>
</>};
const Causes=({f}:{f:number})=><>
{[{title:'没带进来',sub:'本次上下文缺少忌口',n:'01'},{title:'版本混乱',sub:'新旧要求同时存在',n:'02'},{title:'仍然漏用',sub:'要求在，但没有遵守',n:'03'}].map((c,i)=>{const start=i*65;return <g key={c.n} opacity={m(f,start+10,start+28)} transform={`translate(${145+i*555},${m(f,start+10,start+35,420,395)})`}><rect width="520" height="385" rx="16" fill="#14131E" stroke="#775369" strokeWidth="2"/><text x="30" y="53" fill={pink} fontSize="27" fontWeight="700">{c.n}</text><text x="260" y="122" textAnchor="middle" fontSize="44" fontWeight="800">{c.title}</text>
{i===0?<><rect x="133" y="161" width="254" height="94" rx="8" fill="none" stroke="#9B7A90" strokeWidth="3" strokeDasharray="9 9"/><text x="260" y="219" textAnchor="middle" fontSize="29" fill="#D1BAC9">忌口未传入</text></>:i===1?<><rect x="50" y="160" width="195" height="95" rx="8" fill="#35152C" stroke={pink}/><rect x="275" y="160" width="195" height="95" rx="8" fill="#171824" stroke="#AA879E"/><text x="147" y="219" textAnchor="middle" fontSize="33" fontWeight="700">300 元</text><text x="373" y="219" textAnchor="middle" fontSize="33" fontWeight="700">500 元</text></>:<><text x="260" y="194" textAnchor="middle" fontSize="30" fontWeight="700">已提供：不放香菜</text><text x="260" y="253" textAnchor="middle" fontSize="30" fill={pink} fontWeight="700">却推荐了香菜牛肉</text></>}
<text x="260" y="332" textAnchor="middle" fontSize="29" fontWeight="700" fill="#E5D4E0">{c.sub}</text></g>})}
<text x="960" y="851" textAnchor="middle" fontSize="39" fontWeight="800" fill={pink} opacity={m(f,225,245)}>忘事 ≠ 一定是窗口不够大</text>
</>;
const More=()=>{const frame=useCurrentFrame(),part=Math.floor(frame/300),f=frame%300;
const title=['Token，到底是什么？','窗口更大，就够了吗？','为什么又推荐了香菜？'][part];
const sub=['文字 → 切分 → 对应编号','上下文窗口 · 能装下，不等于能理清','同一个结果，可能有不同原因'][part];
const cap=part===0?(f<100?'文字进入模型前，会按规则切成一个个片段。':f<205?'这些片段会变成对应编号，作为模型的处理单位。':'所以多少万 Token，不能直接当成多少万个汉字。'):part===1?(f<125?'换一个更大的操作台，确实能放更多资料。':f<225?'但新旧菜单和不同预算，也可能一起堆了进来。':'台面扩大了，整理资料的工作还是要做。'):(f<80?'可能是早先那句话，这次没有被带进来。':f<145?'可能是资料版本太多，要求混乱了。':f<225?'也可能要求就在眼前，但模型仍然漏用了。':'不能一看到它忘事，就认定是窗口不够大。');
return <AbsoluteFill style={{background:'#090A10',fontFamily:'"PingFang SC", Arial, sans-serif'}}><svg width="1920" height="1080" fill={white}><defs><pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0 H0 V60" fill="none" stroke={pink} strokeOpacity=".035"/></pattern><filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><rect width="1920" height="1080" fill="url(#grid)"/><text x="1805" y="94" textAnchor="end" fontSize="20" fill={pink}>Vivienne的AI圈</text><g opacity={m(f,0,15)}><text x="110" y="202" fontSize="66" fontWeight="700">{title}</text><text x="114" y="263" fontSize="32" fontWeight="600" fill="#E1D7DF">{sub}</text></g><path d="M110 300 H1810" stroke="#FF4FA325"/>
{part===0?<Token f={f}/>:part===1?<Capacity f={f}/>:<Causes f={f}/>}
<path d="M110 899 H1810" stroke="#FF4FA330"/><rect x="110" y="918" width="1700" height="82" rx="12" fill="#16121C"/><text x="960" y="974" textAnchor="middle" fontSize="46" fontWeight="750" fill="white">{cap}</text>
{[0,1,2].map(i=><rect key={i} x={110+i*122} y="1022" width="100" height="4" rx="2" fill={part===i?pink:'#FFFFFF20'}/>)}<text x="1810" y="1033" textAnchor="end" fontSize="18" fill="#B990AE">{['01 / Token','02 / 窗口与容量','03 / 忘记的原因'][part]}</text></svg></AbsoluteFill>};
registerRoot(()=> <Composition id="More" component={More} width={1920} height={1080} fps={30} durationInFrames={900}/>);
