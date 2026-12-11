import React from 'react';
import {AbsoluteFill,Composition,OffthreadVideo,interpolate,registerRoot,staticFile,useCurrentFrame} from 'remotion';
import {TECH_FONT} from './theme';
import captions from './captions.json';
import project from './project.json';

const FPS=project.fps,DURATION=Math.round(project.durationSeconds*FPS);
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
const color={cyan:'#69EAFF',pink:'#FF6BCB',violet:'#C7A2FF',yellow:'#FFE178',white:'#F7FBFF',muted:'#D9DFE9'};

type Point={at:number;label:string;detail?:string;accent?:string};
type Group={at:number;until:number;eyebrow:string;title:string;points:Point[];accent:string};
const groups:Group[]=[
 {at:0,until:5.42,eyebrow:'VIDEO WORKFLOW',title:'按内容选流程',accent:color.pink,points:[{at:0,label:'动效包装',accent:color.violet},{at:2.6,label:'日常口播',accent:color.cyan}]},
 {at:5.42,until:18.68,eyebrow:'MOTION WORKFLOW',title:'工具与合成',accent:color.violet,points:[{at:5.42,label:'Codex 自动剪辑'},{at:10.14,label:'Remotion / HyperFrames',detail:'生成动画效果'},{at:15.72,label:'动效叠加口播'}]},
 {at:18.68,until:25.9,eyebrow:'BENEFIT / TRADEOFF',title:'效果与取舍',accent:color.pink,points:[{at:18.68,label:'动效更炫酷',accent:color.cyan},{at:20.8,label:'制作有取舍',accent:color.pink},{at:22.06,label:'费 token · 耗时较长',accent:color.yellow}]},
 {at:25.9,until:29.72,eyebrow:'TRAINING COST',title:'初期训练',accent:color.pink,points:[{at:25.9,label:'训练更耗时'},{at:27.76,label:'Pro 账号「半管血」',detail:'本人使用感受'}]},
 {at:29.72,until:36.9,eyebrow:'DAILY WORKFLOW',title:'日常口播流程',accent:color.cyan,points:[{at:29.72,label:'日常更常用'},{at:32.42,label:'Codex 接入剪映'},{at:34.3,label:'不费 token',detail:'制作时间短'}]},
 {at:36.9,until:41.08,eyebrow:'TIME / COST',title:'口播制作体验',accent:color.yellow,points:[{at:36.9,label:'5 分钟',detail:'制作 1 分钟口播',accent:color.cyan},{at:39.54,label:'约 3 元',detail:'用户口述单条成本',accent:color.yellow}]},
 {at:41.08,until:43.84,eyebrow:'USE CASE',title:'适合日常制作',accent:color.cyan,points:[{at:41.08,label:'商业 IP 口播',detail:'日常剪辑够用'}]},
 {at:43.84,until:51.58,eyebrow:'HYBRID WORKFLOW',title:'复杂动效组合',accent:color.violet,points:[{at:43.84,label:'需要复杂动效'},{at:46.56,label:'Remotion + Codex',detail:'一起接入剪映'},{at:49.72,label:'剪映导出成片'}]},
 {at:51.58,until:54,eyebrow:'LEARN THE WORKFLOW',title:'想要学习',accent:color.pink,points:[{at:51.58,label:'打「剪辑」',detail:'我来找你'}]},
];

const themes=[
 {at:0,title:'两种剪辑流程',sub:'动效包装 / 日常口播'},
 {at:5.42,title:'自动剪辑',sub:'Codex 动效工作流'},
 {at:10.14,title:'动画插件',sub:'Remotion / HyperFrames'},
 {at:15.72,title:'动效 + 口播',sub:'组合到同一画面'},
 {at:18.68,title:'效果更炫酷',sub:'视觉表现更丰富'},
 {at:20.8,title:'制作有取舍',sub:'费 token · 剪辑耗时'},
 {at:25.9,title:'初期训练',sub:'耗时与账号消耗'},
 {at:29.72,title:'日常口播',sub:'另一种常用方法'},
 {at:32.42,title:'接入剪映',sub:'Codex 帮你剪口播'},
 {at:34.3,title:'不费 token',sub:'制作时间更短'},
 {at:36.9,title:'5 分钟制作',sub:'1 分钟口播'},
 {at:39.54,title:'约 3 元成本',sub:'单条口播 · 本人体验'},
 {at:41.08,title:'商业 IP 口播',sub:'日常剪辑够用'},
 {at:43.84,title:'复杂动效',sub:'两种方法组合使用'},
 {at:46.56,title:'工具组合',sub:'Remotion + Codex → 剪映'},
 {at:49.72,title:'导出成片',sub:'在剪映里完成'},
 {at:51.58,title:'想要学习',sub:'打「剪辑」· 我来找你'},
];
const LeftTitle=()=>{const frame=useCurrentFrame(),sec=frame/FPS;const theme=[...themes].reverse().find(t=>sec>=t.at)||themes[0],age=frame-Math.round(theme.at*FPS),opacity=interpolate(age,[0,8],[0,1],clamp);return <div style={{position:'absolute',left:37,top:147,width:340,color:color.white,textShadow:'0 2px 11px #000,0 2px 2px #000'}}>
 <div style={{fontSize:13,fontWeight:750,letterSpacing:2,color:color.cyan,marginBottom:17}}>CODEX WORKFLOW</div>
 <div style={{opacity,transform:`translateY(${interpolate(age,[0,10],[7,0],clamp)}px)`}}>
 <div style={{fontSize:theme.title.length>8?35:40,fontWeight:850,lineHeight:1.2}}>{theme.title}</div>
 <div style={{fontSize:20,fontWeight:700,lineHeight:1.5,color:color.yellow,marginTop:13}}>{theme.sub}</div>
 <div style={{width:76,height:3,marginTop:22,borderRadius:4,background:`linear-gradient(90deg,${color.cyan},${color.pink})`}}/></div></div>};

const RightCard=()=>{const frame=useCurrentFrame(),sec=frame/FPS,idx=Math.max(0,groups.findIndex(g=>sec>=g.at&&sec<g.until)),g=groups[idx];
 const cue=idx===1?(sec>=15.72?15.72:sec>=10.14?10.14:g.at):idx===5&&sec>=39.54?39.54:g.at,local=frame-Math.round(cue*FPS);
 const enter=(at:number)=>({opacity:interpolate(frame-Math.round(at*FPS),[0,9],[0,1],clamp),transform:`translateY(${interpolate(frame-Math.round(at*FPS),[0,11],[10,0],clamp)}px)`});
 const chip=(label:string,accent:string)=> <div style={{border:`1px solid ${accent}77`,background:`${accent}12`,padding:'13px 12px',borderRadius:13,fontSize:20,fontWeight:800,textAlign:'center',color:accent}}>{label}</div>;
 const row=(p:Point,i:number)=>sec>=p.at&&<div key={p.at} style={{...enter(p.at),display:'flex',alignItems:'center',gap:11,padding:'11px 12px',marginBottom:9,borderRadius:14,border:`1px solid ${(p.accent||g.accent)}55`,background:'#FFFFFF05'}}><span style={{fontSize:15,color:p.accent||g.accent,fontWeight:800}}>{i+1}</span><div style={{flex:1}}><div style={{fontSize:17,fontWeight:750}}>{p.label}</div>{p.detail&&<div style={{fontSize:12,color:'#AEB9CC',marginTop:3}}>{p.detail}</div>}</div><span style={{color:color.cyan}}>✓</span></div>;
 let title=g.title,content:React.ReactNode;
 if(idx===0){content=<div style={{display:'flex',gap:10}}>{g.points.map((p,i)=>sec>=p.at&&<div key={i} style={{...enter(p.at),flex:1,padding:'19px 9px',borderRadius:16,background:`${p.accent}16`,border:`1px solid ${p.accent}66`}}><div style={{fontSize:30,color:p.accent,marginBottom:11}}>{i===0?'✦':'▤'}</div><div style={{fontSize:18,fontWeight:800}}>{p.label}</div><div style={{fontSize:11,color:'#AEB9CC',marginTop:7}}>{i===0?'视觉表现':'剪辑效率'}</div></div>)}</div>}
 else if(idx===1&&sec<10.14){content=<div style={enter(5.42)}><div style={{fontSize:28,fontWeight:850,color:color.violet}}>Codex</div><div style={{fontSize:15,marginTop:10}}>自动剪辑工作流</div><div style={{marginTop:20,display:'flex',gap:6}}>{['理解口播','制作动画','合成画面'].map((x,i)=><span key={x} style={{fontSize:11,padding:'6px',borderRadius:6,background:'#C7A2FF18',color:color.muted}}>{x}</span>)}</div></div>}
 else if(idx===1&&sec<15.72){title='动画工具';content=<div style={enter(10.14)}>{chip('Remotion',color.violet)}<div style={{textAlign:'center',fontSize:12,color:'#AEB9CC',margin:'10px 0'}}>或者</div>{chip('HyperFrames',color.cyan)}<div style={{fontSize:12,color:'#AEB9CC',marginTop:14}}>由 Codex 调用，生成动画效果</div></div>}
 else if(idx===1){title='画面合成';content=<div style={enter(15.72)}><div style={{display:'flex',gap:10}}>{chip('口播',color.cyan)}<span style={{alignSelf:'center',fontSize:25}}>+</span>{chip('动效',color.pink)}</div><div style={{fontSize:20,textAlign:'center',color:color.violet,margin:'13px'}}>↓</div>{chip('同画面呈现',color.violet)}</div>}
 else if(idx===2){content=<>{sec>=18.68&&<div style={{...enter(18.68),padding:15,borderRadius:14,background:'#69EAFF12',border:'1px solid #69EAFF55'}}><div style={{fontSize:11,color:color.cyan}}>优势</div><div style={{fontSize:22,fontWeight:800,marginTop:6}}>动效更炫酷</div></div>}{sec>=20.8&&<div style={{...enter(20.8),padding:15,marginTop:10,borderRadius:14,background:'#FF6BCB12',border:'1px solid #FF6BCB55'}}><div style={{fontSize:11,color:color.pink}}>取舍</div><div style={{fontSize:18,fontWeight:750,marginTop:6}}>{sec>=22.06?'费 token · 时间较长':'制作有取舍'}</div></div>}</>}
 else if(idx===3){content=<><div style={enter(25.9)}><div style={{fontSize:14,color:color.muted}}>初期训练更耗时</div></div>{sec>=27.76&&<div style={enter(27.76)}><div style={{fontSize:35,fontWeight:850,margin:'15px 0',color:color.pink}}>「半管血」</div><div style={{height:14,border:'1px solid #FF6BCB66',borderRadius:6,padding:3}}><div style={{height:'100%',width:`${interpolate(frame-833,[0,24],[100,50],clamp)}%`,background:`linear-gradient(90deg,${color.pink},${color.violet})`,borderRadius:3}}/></div><div style={{fontSize:11,color:'#AEB9CC',marginTop:9}}>Pro 账号 · 本人感受</div></div>}</>}
 else if(idx===4){content=g.points.map(row)}
 else if(idx===5){const cost=sec>=39.54;title=cost?'单条口播成本':'制作效率';content=<div style={enter(cue)}><div style={{fontSize:66,lineHeight:1.1,fontWeight:850,color:cost?color.yellow:color.cyan}}>{cost?'≈ ¥3':'5'}{!cost&&<span style={{fontSize:23}}> 分钟</span>}</div><div style={{fontSize:17,marginTop:14}}>{cost?'一分钟口播的口述成本':'制作 1 分钟口播'}</div><div style={{height:3,margin:'18px 0 9px',background:`linear-gradient(90deg,${color.cyan},${color.pink},${color.yellow})`}}/><div style={{fontSize:11,color:'#AEB9CC'}}>本人使用体验</div></div>}
 else if(idx===6){content=<div style={enter(41.08)}><div style={{width:48,height:48,borderRadius:24,background:'#69EAFF14',border:'1px solid #69EAFF66',display:'flex',justifyContent:'center',alignItems:'center',fontSize:26,color:color.cyan}}>✓</div><div style={{fontSize:26,fontWeight:850,marginTop:13}}>商业 IP 口播</div><div style={{fontSize:14,color:'#AEB9CC',marginTop:9}}>日常剪辑够用</div></div>}
 else if(idx===7){content=<>{sec>=43.84&&<div style={{...enter(43.84),fontSize:15,color:color.muted,marginBottom:12}}>复杂动效 · 组合方案</div>}{sec>=46.56&&<div style={enter(46.56)}><div style={{display:'flex',gap:9}}><div style={{flex:1}}>{chip('Remotion',color.violet)}</div><div style={{flex:1}}>{chip('Codex',color.cyan)}</div></div><div style={{textAlign:'center',fontSize:22,color:color.violet,margin:'10px'}}>↓</div>{chip('接入剪映',color.pink)}</div>}{sec>=49.72&&<div style={{...enter(49.72),marginTop:13,textAlign:'center',fontSize:17,color:color.yellow}}>✓ 导出成片</div>}</>}
 else {content=<div style={enter(51.58)}><div style={{fontSize:12,color:'#AEB9CC'}}>想学这个流程</div><div style={{fontSize:49,fontWeight:850,margin:'10px 0',color:color.white}}>剪辑</div><div style={{width:90,height:3,background:`linear-gradient(90deg,${color.pink},${color.yellow})`}}/><div style={{fontSize:14,color:color.pink,marginTop:13}}>打「剪辑」· 我来找你</div></div>}
 return <div style={{position:'absolute',left:918,top:116,width:330,minHeight:idx===7?310:idx===4?300:210,boxSizing:'border-box',padding:23,borderRadius:23,background:'linear-gradient(140deg,rgba(12,15,29,.97),rgba(7,10,17,.96))',border:`1.2px solid ${g.accent}66`,boxShadow:'0 14px 38px #0009,inset 0 1px 2px #FFFFFF12',color:color.white,...enter(cue)}}><div style={{fontSize:11,fontWeight:750,letterSpacing:1.5,color:g.accent}}>{g.eyebrow}</div><div style={{fontSize:21,fontWeight:800,margin:'8px 0 17px'}}>{title}</div>{content}</div>};

const TopProgress=()=>{const frame=useCurrentFrame(),pct=interpolate(frame,[0,DURATION-1],[0,100],clamp);return <div style={{position:'absolute',top:19,left:20,right:20,height:7,borderRadius:10,background:'rgba(244,247,255,.21)',boxShadow:'0 1px 7px #0009',overflow:'hidden'}}><div style={{width:`${pct}%`,height:'100%',borderRadius:10,background:`linear-gradient(90deg,${color.cyan} 0%,${color.violet} 36%,${color.pink} 70%,${color.yellow} 100%)`,boxShadow:`0 0 10px ${color.pink}`}}/></div>};

const Package:React.FC<{subtitles?:boolean}>=({subtitles=false})=>{const frame=useCurrentFrame(),ms=frame/FPS*1000,caption=captions.find(x=>ms>=x.start_ms&&ms<x.end_ms);return <AbsoluteFill style={{background:'#08090E'}}><div style={{position:'absolute',width:1280,height:720,transform:`scale(${project.width/1280})`,transformOrigin:'top left',fontFamily:TECH_FONT,overflow:'hidden'}}>
 <OffthreadVideo src={staticFile(project.videoFile)} style={{width:'100%',height:'100%',objectFit:'cover'}}/>
 <AbsoluteFill style={{background:'linear-gradient(90deg,rgba(3,4,9,.67) 0%,rgba(3,4,9,.25) 28%,transparent 42%,transparent 65%,rgba(3,4,9,.25) 78%,rgba(3,4,9,.65) 100%),linear-gradient(0deg,rgba(3,4,9,.28),transparent 31%)',pointerEvents:'none'}}/>
 <LeftTitle/><RightCard/>
 {subtitles&&caption&&<div style={{position:'absolute',left:110,right:110,top:606,textAlign:'center',fontSize:27,lineHeight:1.35,fontWeight:650,color:color.white,textShadow:'0 2px 4px black,0 0 3px black',WebkitTextStroke:'0.3px #101018'}}>{caption.text}</div>}
 <TopProgress/>
 </div></AbsoluteFill>};
registerRoot(()=><><Composition id="Clean" component={Package} width={project.width} height={project.height} fps={FPS} durationInFrames={DURATION}/><Composition id="Subtitled" component={Package} defaultProps={{subtitles:true}} width={project.width} height={project.height} fps={FPS} durationInFrames={DURATION}/></>);
