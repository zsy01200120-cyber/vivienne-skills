import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame, interpolate, Easing} from 'remotion';
const ink='#F5EAF3', red='#FF4FA3', paper='#090A10', yellow='#241524';
const clamp={extrapolateLeft:'clamp' as const,extrapolateRight:'clamp' as const};
const ease={...clamp,easing:Easing.bezier(.2,.8,.2,1)};
const mix=(f:number,a:number,b:number,x=0,y=1)=>interpolate(f,[a,b],[x,y],ease);
const Draw=({d,f,start=0,duration=35,color=ink,width=5}:{d:string,f:number,start?:number,duration?:number,color?:string,width?:number})=><path d={d} fill="none" stroke={color} strokeWidth={width} filter="url(#glow)" strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1-mix(f,start,start+duration)}/>;
const Note=({x,y,label,value,color=yellow,rotate=0,opacity=1,scale=1}:{x:number,y:number,label:string,value:string,color?:string,rotate?:number,opacity?:number,scale?:number})=><g opacity={opacity} transform={`translate(${x},${y}) scale(${scale})`}><rect x="0" y="4" width="224" height="152" rx="10" fill={color} stroke="#FF4FA380" strokeWidth="1.5"/><path d="M0 39 L0 14 Q0 4 10 4 L45 4 M179 156 L214 156 Q224 156 224 146 L224 123" fill="none" stroke={red} strokeWidth="3" filter="url(#glow)"/><circle cx="199" cy="29" r="3" fill={red}/><text x="22" y="52" fontSize="26" fontWeight="700" fill="#F0D9E9">{label}</text><path d="M22 68 L201 68" stroke="#FF4FA330"/><text x="22" y="119" fontSize="37" fontWeight="700" fill={ink}>{value}</text></g>;
const Kitchen=()=>{const f=useCurrentFrame();const chapter=f<240?0:f<480?1:2;const local=f-chapter*240;
const titles=['AI 这次能看见什么？','台面大了，也要整理','记忆，要拿出来才有用'];
const subs=['上下文窗口 · 本次能带入的信息容量','上下文工程 · 选择、整理、更新','保存 → 取回 → 放进当前上下文'];
const captions=f<90?'把这次做饭的要求，放上操作台。':f<240?'台面能放多少资料，可以类比上下文窗口。':f<325?'预算改了，旧版本还留在台面上。':f<480?'撤掉旧版本，把当前要求整理清楚。':f<570?'把“不吃香菜”，存进长期档案。':f<650?'下次做饭，再把这条要求取出来。':'存下来了、取出来了、用对了，是三个环节。';
const memoryX=f<525?mix(f,490,525,770,1340):f<580?1340:mix(f,580,635,1340,770);
const memoryY=f<525?mix(f,490,525,492,448):f<580?448:mix(f,580,635,448,492);
return <AbsoluteFill style={{background:paper,fontFamily:'"PingFang SC", "Arial", sans-serif',color:ink}}><svg width="1920" height="1080" viewBox="0 0 1920 1080" fill={ink}>
<defs><pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0 H0 V60" fill="none" stroke="#D64E9B" strokeOpacity=".035" strokeWidth="1"/></pattern><radialGradient id="aura"><stop stopColor="#9A235F" stopOpacity=".2"/><stop offset="1" stopColor="#080910" stopOpacity="0"/></radialGradient><filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><rect width="1920" height="1080" fill="url(#grid)"/>
<path d="M110 300 H1810" stroke="#FF4FA325"/><rect x="110" y="299" width={100+((f*3)%1600)} height="2" fill="#FF4FA360"/>
<text x="1805" y="94" fontSize="20" textAnchor="end" fill={red}>Vivienne的AI圈</text>
<g opacity={mix(local,0,15)} transform={`translate(0,${mix(local,0,20,15,0)})`}><text x="110" y="202" fontSize="66" fontWeight="700">{titles[chapter]}</text><text x="114" y="263" fontSize="32" fontWeight="600" fill="#E1D7DF">{subs[chapter]}</text></g>

<Draw f={f} start={6} d="M152 675 L1132 675 L1202 726 L112 726 Z M139 727 L139 831 M1173 727 L1173 831 M166 745 L166 821 M1146 745 L1146 821" duration={55}/>
<Draw f={f} start={30} d="M223 783 L1079 783 M270 728 L270 778 M1040 728 L1040 778" width={3}/>
<g opacity={mix(f,55,80)}><text x="588" y="774" fontSize="30" fontWeight="700" letterSpacing="3">本次上下文</text></g>
<Note x={240} y={mix(f,40,70,380,492)} label="用餐人数" value="6 个人" rotate={-5} opacity={mix(f,40,55)} color="#171824"/>
{f<350&&<Note x={490+mix(f,325,350,0,-50)} y={mix(f,65,95,370,490)+mix(f,325,350,0,100)} label={f>=240?'旧预算':'预算'} value="300 元" rotate={f>=240?-8:3} opacity={mix(f,65,80)*(1-mix(f,325,350))}/>}
{f>=260&&<Note x={mix(f,325,370,615,498)} y={mix(f,260,290,310,390)+mix(f,325,370,0,100)} label="当前预算" value="500 元" rotate={mix(f,325,370,7,2)} opacity={mix(f,260,285)} color="#171824"/>}
{f<480?<Note x={770} y={mix(f,90,120,380,492)} label="用餐忌口" value="不放香菜" color="#35152C" rotate={-3} opacity={mix(f,90,108)}/>:<Note x={memoryX} y={memoryY} label="用餐偏好" value="不放香菜" color="#35152C" rotate={-3} scale={f>=525&&f<580?.9:1}/>}
{f>=300&&f<350&&<Draw f={f} start={300} duration={20} d="M516 567 L681 607 M679 564 L520 607" color={red} width={7}/>}
{f>=380&&f<480&&<Draw f={f} start={380} duration={35} d="M791 478 H755 V659 H1010 V478 H975" color={red} width={4}/>}
<g opacity={mix(f,480,495)}><Draw f={f} start={480} duration={35} d="M1300 369 L1660 369 L1660 786 L1300 786 Z M1319 397 L1640 397 L1640 645 L1319 645 Z M1301 673 L1658 673 M1321 787 L1321 823 M1639 787 L1639 823"/><circle cx="1616" cy="530" r="5" fill={ink}/><path d="M1460 709 L1500 709" stroke={ink} strokeWidth="5" strokeLinecap="round"/><text x="1480" y="342" textAnchor="middle" fontSize="38" fontWeight="800">长期档案</text></g>
{f>=488&&f<580&&<Draw f={f} start={488} duration={30} d="M1020 480 Q1160 354 1280 448 L1256 415 M1280 448 L1238 450" color={red} width={4}/>}
{f>=585&&<Draw f={f} start={585} duration={35} d="M1290 601 Q1198 671 1019 614 L1043 645 M1019 614 L1058 600" color={red} width={4}/>}
{chapter===0&&<g opacity={mix(f,130,150)}><Draw f={f} start={130} duration={25} d="M340 422 Q619 340 888 424 M875 402 L890 424 L861 427" width={3} color={red}/><text x="493" y="361" fontSize="34" fontWeight="700" fill={red}>这次带进来的资料</text></g>}
{chapter===1&&<g opacity={mix(f,365,390)}><text x="1230" y="465" fontSize="34" fontWeight="700" fill={red}>更新当前版本</text><text x="1230" y="518" fontSize="32" fontWeight="600">人数 · 保留</text><text x="1230" y="564" fontSize="32" fontWeight="600">预算 · 更新</text><text x="1230" y="610" fontSize="32" fontWeight="600">忌口 · 保留</text></g>}
<rect x="110" y="899" width="1700" height="2" fill="#FF4FA330"/><rect x="110" y="918" width="1700" height="82" rx="12" fill="#16121C"/><text x="960" y="974" textAnchor="middle" fontSize="46" fontWeight="750" fill="#FFFFFF">{captions}</text>
{[0,1,2].map((n)=><g key={n}><rect x={110+n*122} y="1022" width="100" height="4" rx="2" fill={n===chapter?red:'#FFFFFF20'}/></g>)}
<text x="1810" y="1033" textAnchor="end" fontSize="18" fill="#B990AE">{['01 / 上下文窗口','02 / 上下文工程','03 / 记忆'][chapter]}</text>
</svg></AbsoluteFill>};
registerRoot(()=> <Composition id="Kitchen" component={Kitchen} width={1920} height={1080} fps={30} durationInFrames={720}/>);
