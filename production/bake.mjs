import fs from "node:fs";
import {sample,soundsBetween,secondsPerTick} from "../web/src/renderers/timeline.mjs";
const [source,target,kind="full"]=process.argv.slice(2);
const replay=JSON.parse(fs.readFileSync(source,"utf8"));
const showcase=kind==="showcase";
if(showcase && (replay.id!=="match-0057" || replay.version!=="1.0.0" ||
  !replay.frames[49]?.events.some(e=>e.type==="out"&&e.seat===7))) throw Error("样片使用初届第 057 场");
const shots=showcase?[
  {a:.45,b:4.65,duration:3.7,subjects:[0],title:"01   跨洞起跳",caption:"01 号越过空洞，落在顶层外沿"},
  {a:46.9,b:50.15,duration:4.0,subjects:[3,7],title:"02   双人连坠",caption:"04 与 08 号抢到同一落点，一起跌出底层"}
]:[{a:0,b:replay.ticks,duration:replay.ticks*secondsPerTick,subjects:null,title:replay.id,caption:""}];
if(!showcase){
  const winner=replay.standings.find(player=>player.rank===1);
  const seat=String(winner.seat+1).padStart(2,"0");
  shots.push({a:replay.ticks,b:replay.ticks,duration:1.5,subjects:null,
    title:"比赛结束",caption:`${seat} 号夺冠　·　共 ${replay.ticks} 回合`});
}
const frames=[],sounds=[],titles=[];let start=0;
for(const s of shots) {
  const count=Math.ceil(s.duration*30);
  titles.push({start,end:start+count/30,title:s.title,caption:s.caption});
  for(let n=0;n<count;n++){
    const time=s.a+(s.b-s.a)*n/Math.max(1,count-1);
    const pose=sample(replay,time,s.subjects);
    frames.push(pose);
  }
  for(const cue of soundsBetween(replay,s.a,s.b))
    sounds.push({at:start+(cue.time-s.a)/(s.b-s.a)*(count-1)/30,sound:cue.sound});
  start+=count/30;
}
fs.writeFileSync(target,JSON.stringify({fps:30,frames,sounds,titles,match:replay.id,mode:replay.mode||"classic"},
  (key,value)=>typeof value==="number"?Math.round(value*10000)/10000:value));
