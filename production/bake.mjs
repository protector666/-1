import {commentary} from "../web/src/renderers/commentary.mjs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {createHash} from "node:crypto";
import fs from "node:fs";
import {gunzipSync} from "node:zlib";
import {sample,soundsBetween,tickDuration,modelNames} from "../web/src/renderers/timeline.mjs";
const [source,target,kind="full"]=process.argv.slice(2);
const raw=fs.readFileSync(source);
const replay=JSON.parse((raw[0]===31?gunzipSync(raw):raw).toString("utf8"));
const models={};
const installed=fileURLToPath(new URL("../web/public/characters/",import.meta.url));
for(const {bot} of replay.frames[0].players){
  if(replay.characters){
    const name=replay.characters[bot]?.asset;
    if(!/^[a-f0-9]{64}\.glb$/.test(name))throw Error("未登记模型 "+bot);
    let file=path.resolve(path.dirname(source),"../models",name);
    if(!fs.existsSync(file)){
      // Standalone CLI reconstructions may be outside the source season.
      const model=replay.characters[bot].model;
      if(!/^[a-z][a-z0-9_-]{0,63}$/.test(model))throw Error("无效模型 "+bot);
      file=path.join(installed,model+".glb");
    }
    if(createHash("sha256").update(fs.readFileSync(file)).digest("hex")+".glb"!==name)throw Error("模型校验失败 "+bot);
    models[bot]=file;
  }else{
    if(!modelNames[bot])throw Error("旧赛季缺少角色映射 "+bot);
    models[bot]=path.join(installed,modelNames[bot]+".glb");
  }
}
const fps=replay.stepHz||30;
const showcase=kind==="showcase";
if(showcase && (replay.id!=="match-0057" || replay.version!=="1.0.0" ||
  !replay.frames[49]?.events.some(e=>e.type==="out"&&e.seat===7))) throw Error("样片使用初届第 057 场");
const shots=showcase?[
  {a:.45,b:4.65,duration:3.7,subjects:[0],title:"01   跨洞起跳",caption:"01 号越过空洞，落在顶层外沿"},
  {a:46.9,b:50.15,duration:4.0,subjects:[3,7],title:"02   双人连坠",caption:"04 与 08 号抢到同一落点，一起跌出底层"}
]:[{a:0,b:replay.ticks,duration:replay.ticks*tickDuration(replay),subjects:null,title:replay.id,caption:""}];
if(!showcase){
  const winner=replay.standings.find(player=>player.rank===1);
  const seat=String(winner.seat+1).padStart(2,"0");
  const verdict=commentary(replay).captions.find(c=>c.tick===replay.ticks);
  shots.push({a:replay.ticks,b:replay.ticks,duration:verdict?2.5:1.5,subjects:null,
    title:"比赛结束",caption:`${seat} 号夺冠　·　${verdict?verdict.line+"　·　":""}${replay.stepHz?(replay.ticks/replay.stepHz).toFixed(2)+" 秒":replay.ticks+" 回合"}`});
}
const frames=[],sounds=[],titles=[];let start=0;
for(const s of shots) {
  const count=Math.round(s.duration*fps);
  titles.push({start,end:start+count/fps,title:s.title,caption:s.caption});
  for(let n=0;n<count;n++){
    const time=replay.stepHz?Math.min(s.b,s.a+n*replay.stepHz/fps):s.a+(s.b-s.a)*n/Math.max(1,count-1);
    const pose=sample(replay,time,s.subjects);
    frames.push(pose);
  }
  for(const cue of soundsBetween(replay,s.a,s.b))
    sounds.push({at:start+(cue.time-s.a)/(s.b-s.a)*(count-1)/fps,sound:cue.sound});
  start+=count/fps;
}
if(!showcase && replay.stepHz){
  for(const c of commentary(replay).captions){
    const end=Math.min(c.end,replay.ticks);
    if(end-c.tick<18)continue;
    titles.push({start:c.tick/fps,end:end/fps,title:"",caption:c.line,overlay:true});
  }
}
fs.writeFileSync(target,JSON.stringify({models,edition:replay.version==="6.0.0"?"V6  ·  "+({roller:"滚筒",ice:"薄冰",bridge:"窄桥",grab:"抓人",classic:"经典"}[replay.mode]||"实赛"):replay.characters&&replay.frames[0].players.every(p=>modelNames[p.bot])?"新陪练":"",fps,frames,sounds,titles,match:replay.id,mode:replay.mode||"classic"},
  (key,value)=>typeof value==="number"?Math.round(value*10000)/10000:value));
