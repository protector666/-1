import {stadium} from "../src/renderers/stadium";
import {drawSampled} from "../src/renderers/hexAGone";
import {commentary} from "../src/renderers/commentary.mjs";
import {actionsThrough} from "../src/renderers/actions.mjs";

const $=q=>document.querySelector(q);
const {cases,assets,credits}=JSON.parse($("#bundle").textContent);
$("pre").textContent=credits.join("\n\n");
const bytes=s=>Uint8Array.from(atob(s),ch=>ch.charCodeAt(0));
const models=Object.fromEntries(Object.entries(assets).map(([key,data])=>
  [key,URL.createObjectURL(new Blob([bytes(data)],{type:"model/gltf-binary"}))]));
const unpack=data=>new Response(new Blob([bytes(data)]).stream().pipeThrough(new DecompressionStream("gzip"))).json();
const seat=n=>String(n+1).padStart(2,"0")+" 号";

let panels=[],cursor=0,limit=0,playing=false,prior=0,generation=0,auto=true;
function panel(replay,lane,trial){
  const root=$("#card").content.firstElementChild.cloneNode(true);
  $(".grid").append(root);
  const el=q=>root.querySelector(q);
  el(".row b").textContent=(lane?"B":"A")+"   /   v"+replay.version.split(".")[0];
  el(".row span").textContent=trial.notes[lane];
  const palette=Object.fromEntries(Object.entries(replay.characters).map(([id,c])=>[id,{...c,modelUrl:models[c.asset]}]));
  let stage,canvas=el("canvas"),flat=false,localTime=0;
  function fallback(){
    if(flat || !root.isConnected)return;
    flat=true;
    const fresh=canvas.cloneNode();
    canvas.replaceWith(fresh);
    canvas=fresh;
    drawSampled(canvas.getContext("2d"),replay,localTime,-1,palette,auto);
  }
  try{stage=stadium(canvas,replay,palette,fallback)}catch{fallback()}
  const {captions}=commentary(replay);
  const total=key=>actionsThrough(replay,localTime|0).reduce((n,row)=>n+row[key],0);
  // Persist brief events when a screen refresh skips over a 60 Hz tick.
  let recent;
  const notices=replay.frames.map(f=>{
    const ice=f.events.find(e=>e.type==="ice" && e.left===0);
    const grabbed=f.events.find(e=>e.type==="grab");
    const broken=f.events.filter(e=>e.type==="break").length;
    let line;
    if(ice)line="中层 "+(91+ice.index)+" 号薄冰破碎";
    if(broken>=4)line=broken+" 块砖同时消失";
    if(grabbed)line=seat(grabbed.seat)+" 抓住 "+seat(grabbed.target);
    if(line)recent={tick:f.tick,line};
    return recent && f.tick-recent.tick<48 ? recent : null;
  });
  let last=-1;
  function render(t,force=false){
    localTime=Math.min(t,replay.ticks);
    if(!force && last===localTime && localTime===replay.ticks)return;
    if(flat)drawSampled(canvas.getContext("2d"),replay,localTime,-1,palette,auto);
    else stage.update(localTime,-1,auto);
    const tick=Math.floor(localTime);
    if(!force&&last===tick)return;
    last=tick;
    const f=replay.frames[tick],alive=f.players.filter(p=>p.alive).length;
    const atEnd=tick===replay.ticks;
    const cap=captions.find(c=>c.tick<=tick && c.end>tick);
    const notice=notices[tick],winner=replay.standings[0];
    let line=notice && (!cap || notice.tick>=cap.tick) ? notice.line : cap?.line||"比赛进行中";
    if(atEnd)line=seat(winner.seat)+" "+palette[winner.bot].name+" 夺冠 · "+(cap?.line||"比赛结束");
    const detail=replay.mode==="grab"?"成功抓取 "+total("grab")+" 次":
      (replay.mode==="ice"?"中层余冰 ":"滚筒余砖 ")+f.tiles[replay.mode==="ice"?1:0].replaceAll("0","").length+" 块";
    el(".clock").textContent=(atEnd?"已结束 · ":"")+"F"+tick+"  /  "+(tick/60).toFixed(2)+" s";
    el(".status").textContent="存活 "+alive+" / 8　　"+detail+"　　碰撞 "+total("collision")/2+" 次　　救稳 "+total("recover")+" 次";
    el(".note").textContent=tick===0?"八席就位 · "+(flat?"二维回放":"三维回放"):line;
  }
  return {render,dispose:()=>{root.remove();stage?.dispose()}};
}
function show(time,force=false){
  cursor=Math.min(limit,Math.max(0,time));
  $("#time").value=Math.floor(cursor);
  $("output").textContent=(cursor/60).toFixed(2)+" / "+(limit/60).toFixed(2)+" s";
  for(const p of panels)p.render(cursor,force);
}
function pause(){
  playing=false;$("#play").textContent="播放";
}
function seek(t){pause();show(t)}
function animate(now){
  if(!playing)return;
  const dt=Math.min(160,now-prior);
  prior=now;
  show(cursor+.06*dt*Number($("#rate").value));
  if(cursor>=limit)pause();
  else requestAnimationFrame(animate);
}
function toggle(){
  if(playing)return pause();
  if(!panels.length)return;
  if(cursor>=limit)show(0);
  $("#play").textContent="暂停";playing=true;prior=performance.now();requestAnimationFrame(animate);
}
async function select(index){
  pause();
  const id=++generation;
  for(const p of panels)p.dispose();
  panels=[];limit=0;
  const trial=cases[index];
  const replays=await Promise.all(trial.data.map(unpack));
  if(id!==generation)return;
  $("h1").textContent=trial.label+"第 "+String(trial.match).padStart(3,"0")+" 场  /  同场对照";
  document.querySelectorAll("nav button").forEach((b,j)=>b.setAttribute("aria-pressed",String(j===index)));
  panels=replays.map((r,i)=>panel(r,i,trial));
  limit=Math.max(...replays.map(r=>r.ticks));
  $("#time").max=limit;
  $("#guide").textContent=index===2?"两场均为 v6 陪练赛，替换其中两种策略，结果仅反映本场。":"两边起点、席位和种子一致。新版陪练会读取实际转速和薄冰耐久。";
  $("#source").textContent="赛季 A · "+trial.keys[0]+"　赛季 B · "+trial.keys[1];
  $("#cues").replaceChildren(...trial.cues.map(([tick,title])=>{
    const b=document.createElement("button"),tag=document.createElement("i");
    tag.textContent="F"+tick;b.append(tag,title);b.onclick=()=>seek(tick);return b;
  }));
  show(0,true);
}
$("#play").onclick=toggle;
$("#prev").onclick=()=>seek(Math.ceil(cursor)-1);
$("#next").onclick=()=>seek(Math.floor(cursor)+1);
$("#time").oninput=e=>seek(Number(e.target.value));
$("#view").onclick=()=>{auto=!auto;$("#view").textContent=auto?"导播镜头":"固定全景";show(cursor,true)};
window.addEventListener("keydown",e=>{
  if(e.target.matches("select,input")||e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.code==="Space"){e.preventDefault();toggle()}
  if(e.key==="ArrowLeft"){e.preventDefault();$("#prev").click()}
  if(e.key==="ArrowRight"){e.preventDefault();$("#next").click()}
});
function open(i){select(i).catch(e=>{$("#guide").textContent="载入回放失败，请使用较新版 Chrome 或 Edge。";console.error(e)})}
cases.forEach((trial,i)=>{
  const b=document.createElement("button");b.textContent=trial.label;b.onclick=()=>open(i);$("nav").append(b);
});
open(0);
