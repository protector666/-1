// World axes: X across the board, Y up, Z towards the near edge.
// Both playback and Blender sample these functions at fractional referee ticks.
export const cells = [];
for (let q=-5;q<=5;q++) for (let r=-5;r<=5;r++) if(Math.abs(q+r)<=5) cells.push([q,r]);
const clamp = n => Math.max(0,Math.min(1,n));
const mix = (a,b,t) => a+(b-a)*t;
const smooth = n => {const t=clamp(n); return t*t*(3-2*t)};
const phase = (v,a,b) => smooth((v-a)/(b-a));
const TAU=2*Math.PI, H=3.1;
export const secondsPerTick=.42;
export const modelNames={random_walker:"deepseek",space_maximizer:"sol",island_cutter:"fable",edge_conserver:"qwen"};

function surface(q,r,layer,time,drum) {
  if(!drum) return [Math.sqrt(3)*(q+r*.5),H*layer,r*1.5,0];
  const angle=(r+time/3)*TAU/11, radius=3;
  return [Math.sqrt(3)*(q+r*.5),radius*Math.cos(angle)+layer*H,radius*Math.sin(angle),angle];
}
function heading(replay,index,seat) {
  for(let i=index;i>0;i--){
    const p=replay.frames[i].players[seat], old=replay.frames[i-1].players[seat];
    const action=replay.frames[i].actions[seat];
    if((p.q!==old.q || p.r!==old.r) && Number.isInteger(action?.dir))
      return Math.PI/2+action.dir*Math.PI/3;
  }
  return 0;
}
function actor(replay,frame,prev,p,u,time,drum) {
  const old=prev.players[p.seat], kind=frame.actions[p.seat]?.type;
  const jump=(kind==="JUMP"||kind==="DIVE") && (p.q!==old.q||p.r!==old.r);
  const dive=jump && kind==="DIVE", falling=p.layer<old.layer;
  const travel=jump?phase(u,.12,.80):smooth(u);
  let destQ=p.q,destR=p.r;
  if(drum && Math.abs(destR-old.r)>5){
    destR+=destR<old.r?11:-11;
    destQ+=Math.floor(p.r/2)-Math.floor(destR/2);
  }
  const q=mix(old.q,destQ,travel), r=mix(old.r,destR,travel);
  const fallT=clamp((u-(jump?.68:.18))/(jump?.32:.82));
  const layer=mix(old.layer,p.layer,fallT*fallT);
  let [x,baseY,z,tilt]=surface(q,r,layer,time,drum);
  if(drum) x=Math.sqrt(3)*mix(old.q+old.r*.5,p.q+p.r*.5,travel);
  const air=Math.sin(Math.PI*clamp((u-.12)/.68));
  const moving=old.q!==p.q||old.r!==p.r;
  const stride=moving&&!jump?Math.sin(Math.PI*time)*.86:0;
  const hop=jump?air*(dive?1.05:1.5):Math.abs(stride)*.15;
  const prep=jump?(Math.sin(Math.PI*clamp(u/.18))*.25+Math.sin(Math.PI*clamp((u-.80)/.20))*.18):0;
  const a=heading(replay,Math.max(0,frame.tick-1),p.seat),b=heading(replay,frame.tick,p.seat);
  const yaw=a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*phase(u,0,.35);
  const grabbing=frame.events.some(e=>e.type==="grab"&&(e.seat===p.seat||e.target===p.seat));
  const prone=dive?phase(u,.16,.55):old.recovery?1-phase(u,.10,.9):0;
  const pitch=prone*1.02+ (falling?.45*Math.sin(Math.PI*fallT):0);
  const destination=surface(p.q,p.r,p.layer,time,drum);
  // Co-located contenders stay distinguishable even on a simultaneous fall.
  function laneOffset(snapshot,player){
    const peers=snapshot.players.filter(o=>(o.alive||o.out===snapshot.tick)&&o.q===player.q&&o.r===player.r&&o.layer===player.layer);
    return peers.length>1?(peers.indexOf(player)-(peers.length-1)/2)*1.0:0;
  }
  const spread=mix(laneOffset(prev,old),laneOffset(frame,p),travel);
  return {seat:p.seat,bot:p.bot,x:x+spread,y:baseY+hop,z,tilt,yaw,pitch,
    squash:1-prep,leg:stride,arm:grabbing?-1.2:jump?-air*1.0:0,
    visible:p.alive||(old.alive&&u<1),falling,source:old.layer,layer:p.layer,
    landing:jump&&u>.1&&u<.84&&p.alive?destination.slice(0,3):null,
    shadow:[x+spread,baseY+.03,z],air:hop};
}
export function wideCamera(drum,focus=-1){
  return {target:[0,focus>=0?focus*H:drum?.5:3.9,0],width:focus>=0||drum?24:34};
}
function groupCamera(subjects) {
  const center=[0,0,0];
  for(const a of subjects){center[0]+=a.x;center[1]+=a.y+.8;center[2]+=a.z}
  for(let i=0;i<3;i++)center[i]/=subjects.length;
  const spread=Math.max(...subjects.map(a=>Math.hypot(a.x-center[0],a.z-center[2])));
  return {target:center,width:Math.max(subjects.length>1?14:10.5,spread*2.5+5)};
}
function featuredSeats(frame,tag){
  switch(tag){
    case "短抓争砖": return frame.events.filter(e=>e.type==="grab").flatMap(e=>[e.seat,e.target]);
    case "极限跳板": return frame.events.filter(e=>e.type==="jump" && e.gap).map(e=>e.seat);
    case "飞扑抢砖": return frame.events.filter(e=>e.type==="dive").map(e=>e.seat);
    case "同时淘汰": return frame.events.filter(e=>e.type==="out").map(e=>e.seat);
    case "滚筒失足": return frame.events.filter(e=>e.type==="out" && e.reason==="rotation").map(e=>e.seat);
    case "薄冰破裂": return frame.events.filter(e=>e.type==="fall" && e.from>=1 && e.to<1).map(e=>e.seat);
    case "高空连坠": return frame.events.filter(e=>e.type==="fall" && e.from-e.to>=2).map(e=>e.seat);
    default: return [];
  }
}
function director(replay,time,actors,drum,shot) {
  if(shot?.length)return groupCamera(shot.map(s=>actors[s]));
  const base=wideCamera(drum),center=[0,0,0];
  let total=0,strongest=0,width=0;
  for(const mark of replay.marks){
    const strength=phase(time,mark.tick-2.4,mark.tick-.9)*(1-phase(time,mark.tick,mark.tick+1.7));
    if(!strength)continue;
    const seats=[...new Set(featuredSeats(replay.frames[mark.tick],mark.tag))];
    if(!seats.length)continue;
    const view=groupCamera(seats.map(seat=>actors[seat]));
    for(let i=0;i<3;i++)center[i]+=view.target[i]*strength;
    width+=view.width*strength;total+=strength;strongest=Math.max(strongest,strength);
  }
  if(!total)return base;
  const blend=.83*strongest*phase(time,0,2.5);
  return {target:base.target.map((n,i)=>mix(n,center[i]/total,blend)),width:mix(base.width,width/total,blend)};
}
export function sample(replay,time,shot=null) {
  time=Math.min(replay.ticks,Math.max(0,time));
  const i=Math.ceil(time),f=replay.frames[i],prev=replay.frames[Math.max(0,i-1)],u=i===0?1:1+time-i;
  const drum=replay.mode==="roller"||f.mode==="roller";
  const actors=f.players.map(p=>actor(replay,f,prev,p,u,time,drum));
  const tiles=[];
  for(let layer=0;layer<3;layer++)for(let j=0;j<cells.length;j++){
    const old=+prev.tiles[layer][j],next=+f.tiles[layer][j];
    if(!old&&!next)continue;
    const [q,r]=cells[j], [x,y,z,tilt]=surface(q,r,layer,time,drum);
    const fall=!next?phase(u,.12,.92):0;
    if(fall>=1)continue;
    const crack=u<.48?old:next||old;
    let opacity=1;
    for(const a of actors){
      if(!a.visible||!a.falling||layer<=a.layer)continue;
      const separation=Math.hypot(x-a.x,z-a.z);
      const cutaway=1-phase(separation,2.5,5);
      opacity=Math.min(opacity,1-.83*cutaway*phase(u,0,.22));
    }
    tiles.push({id:layer*91+j,layer,x,y:y-fall*1.65,z,tilt:tilt+fall*.33,
      scale:1-fall*.96,state:crack||1,opacity,ice:f.mode==="ice"&&layer===1});
  }
  return {time,drum,actors,tiles,camera:director(replay,time,actors,drum,shot)};
}
export function soundsBetween(replay,start,end){
  const sounds=[];
  for(let i=Math.max(1,Math.floor(start)+1);i<=Math.min(replay.ticks,Math.ceil(end));i++){
    const f=replay.frames[i],prev=replay.frames[i-1];
    const add=(sound,offset)=>{
      const time=i-1+offset;
      if(time>start&&time<=end)sounds.push({time,sound});
    };
    if(f.events.some(e=>e.type==="dive"||e.type==="jump")){add("jump",.16);add("land",.82);}
    if(f.events.some(e=>e.type==="fall"))add("fall",.49);
    if(f.tiles.some((row,z)=>row!==prev.tiles[z]))add("crack",.42);
    if(f.events.some(e=>e.type==="grab"))add("grab",.13);
    if(Object.values(f.actions).some(a=>a?.type==="MOVE"))add("step",.69);
  }
  return sounds.sort((a,b)=>a.time-b.time);
}
