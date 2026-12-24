import {useEffect,useRef,useState} from "react";
import {MatchScene} from "../components/MatchScene";
import {Loading,useLoad} from "../components/Loading";
import type {Palette,Replay} from "../types";

const colors=["#68d9bf","#ffba65","#f596ab"];
const palette:Palette=Object.fromEntries(["space_maximizer","island_cutter","random_walker"].map((id,i)=>[id,{id,name:["外侧","中间","后排"][i],tag:"试验席位",color:colors[i]}]));
const names:Record<string,string>={collision:"碰撞传力",imbalance:"外侧失衡",plant:"救步落脚",recover:"恢复平衡",miss:"救步踩空",jump:"起跳",dive:"飞扑",land:"落地"};
function panelEvents(replay:Replay){
  return replay.frames.flatMap(frame=>frame.events.filter(event=>names[event.type] && (event.type==="collision" || event.seat===0))
    .map(event=>({tick:frame.tick,label:names[event.type]})));
}
function Panel({replay,time,title}:{replay:Replay;time:number;title:string}){
  const [,fallback]=useState(false);
  const events=panelEvents(replay), current=events.filter(e=>e.tick<=time).at(-1);
  return <section className="panel"><h2>{title}</h2><div className="screen-wrap">
    <MatchScene replay={replay} palette={palette} time={time} layer={-1} camera="director" onFallback={fallback}/>
    <div className="tick-hud">{current?.label||(replay.sideView?"准备":"三人同砖")}</div></div>
    <p>{events.filter(e=>replay.sideView?["起跳","飞扑","落地"].includes(e.label):["救步落脚","恢复平衡","救步踩空"].includes(e.label)).slice(0,3).map(e=>e.label+" "+(e.tick/60).toFixed(2)+" 秒").join("　·　")}</p></section>;
}
export function ContactTrial({kind="legacy"}:{kind?:"legacy"|"jumps"|"contact"}){
  const jumps=kind==="jumps";
  const file=jumps?"jumps-v4":kind==="contact"?"contact-v4":"contact";
  const trial=useLoad(async()=>{
    const res=await fetch("./trials/"+file+".json");if(!res.ok)throw Error();
    return await res.json() as Record<string,Replay>;
  },file);
  const [time,setTime]=useState(0),[play,setPlay]=useState(false);
  const clock=useRef(0);
  const end=trial.value?Object.values(trial.value)[0].ticks:0;
  useEffect(()=>{
    if(!play)return;
    let id=0,last=performance.now();
    const move=(now:number)=>{
      clock.current=Math.min(end,clock.current+(now-last)*.03);last=now;setTime(clock.current);
      if(clock.current===end)setPlay(false);else id=requestAnimationFrame(move);
    };
    id=requestAnimationFrame(move);return ()=>cancelAnimationFrame(id);
  },[play,end]);
  function seek(t:number){setPlay(false);clock.current=t;setTime(t);}
  if(!trial.value)return <main><Loading error={trial.error}/></main>;
  const shots=jumps?[["standing","原地跳"],["running","助跑前跳"],["dive","助跑飞扑"]]:[["adjacent","有邻砖"],["gap","无邻砖"]];
  return <main className="trial-page"><a href="#game/hex-a-gone">← 返回观赛台</a><h1>{jumps?"固定侧机位 · 三种起跳":"三人同砖 · 救步对照"}</h1>
    <p>{jumps?"三名同体型选手在同一帧从中央砖起跳。镜头位置、缩放和播放时钟相同。":"01 号在外侧，02 号居中，03 号从后排撞入。两边共用同一组起点、速度和控制输入。"} 三维画面中，绿色脚圈表示承重，红色表示悬空。</p>
    <div className={"trial-grid"+(jumps?" three-shots":"")}>{shots.map(([id,title])=><Panel key={id} replay={trial.value![id]} title={title} time={time}/>)}</div>
    <div className="trial-controls"><button className="primary" onClick={()=>{if(time>=end)seek(0);setPlay(!play)}}>{play?"暂停":"半速播放"}</button>
    <button onClick={()=>seek(Math.max(0,Math.ceil(time)-1))}>上一帧</button><button onClick={()=>seek(Math.min(end,Math.floor(time)+1))}>下一帧</button>
    <input aria-label="对照试验进度" type="range" min={0} max={end} step="any" value={time} onChange={e=>seek(+e.target.value)}/>
    <output>{(time/60).toFixed(2)} 秒</output></div></main>;
}

