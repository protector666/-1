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
export const tickDuration=replay=>replay.stepHz?1/replay.stepHz:secondsPerTick;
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
function featuredSeats(frame,tag,prev){
  switch(tag){
    case "身体碰撞": return frame.events.filter(e=>e.type==="collision").flatMap(e=>e.seats);
    case "主动离地": return frame.events.filter(e=>e.type==="depart").map(e=>e.seat);
    case "救步未稳": return frame.events.filter(e=>e.type==="unsteady").map(e=>e.seat);
    case "救步成功": return frame.events.filter(e=>e.type==="recover").map(e=>e.seat);
    case "救步踩空": return frame.events.filter(e=>e.type==="miss").map(e=>e.seat);
    case "边缘失衡": return frame.events.filter(e=>e.type==="imbalance").map(e=>e.seat);
    case "穿层坠落": return frame.events.filter(e=>e.type==="fall").map(e=>e.seat);
    case "短抓争砖": return frame.events.filter(e=>e.type==="grab").flatMap(e=>[e.seat,e.target]);
    case "极限跳板": return frame.events.filter(e=>e.type==="jump" && e.gap).map(e=>e.seat);
    case "飞扑抢砖": return frame.events.filter(e=>e.type==="dive").map(e=>e.seat);
    case "同时淘汰": return frame.events.filter(e=>e.type==="out").map(e=>e.seat);
    case "滚筒失足": return frame.events.filter(e=>e.type==="out" && e.reason==="rotation").map(e=>e.seat);
    case "薄冰破裂": {
      const ids=frame.events.filter(e=>e.type==="ice" && e.left===0).map(e=>91*e.layer+e.index);
      const seats=prev?.players.filter(p=>p.alive && p.support?.some(id=>ids.includes(id))).map(p=>p.seat);
      return seats?.length?seats:frame.events.filter(e=>e.type==="fall" && e.from>=1 && e.to<1).map(e=>e.seat);
    }
    case "高空连坠": return frame.events.filter(e=>e.type==="fall" && e.from-e.to>=2).map(e=>e.seat);
    default: return [];
  }
}
// Smoothly frame the living field along both projected camera axes. Keep an
// eliminated runner for a short lead-out so the camera cannot jump at a verdict.
const rollerPaths=new WeakMap();
function rollerCamera(replay,time){
  if(!rollerPaths.has(replay)){
    const raw=replay.frames.map(f=>{
      const live=f.players.filter(p=>p.alive || (p.out!=null && f.tick-p.out<=10));
      const mid=k=>{
        const values=live.map(p=>p[k]);
        return (Math.min(...values)+Math.max(...values))/2;
      };
      const target=[mid("x"),mid("y")+1,mid("z")];
      return {target,live};
    });
    const views=raw.map(({live},i)=>{
      const target=[0,0,0];
      for(let offset=-18;offset<=18;offset++){
        const p=raw[Math.max(0,Math.min(i+offset,raw.length-1))].target;
        for(let k=0;k<3;k++)target[k]+=p[k]*(19-Math.abs(offset))/361;
      }
      let width=8.4;
      for(const p of live){
        const dx=p.x-target[0],dz=p.z-target[2];
        const h=dx*.956-dz*.293;
        const v=(p.y+1-target[1])*.782-(dx*.293+dz*.956)*.623;
        width=Math.max(width,2*Math.abs(h)+3.4,(Math.abs(v)+1.64)*32/9);
      }
      return {target,width};
    });
    // Limit zoom rate in both directions without ever clipping the required width.
    for(const step of [1,-1]){
      for(let i=step>0?1:views.length-2;i>=0&&i<views.length;i+=step)
        views[i].width=Math.max(views[i].width,views[i-step].width-.11);
    }
    rollerPaths.set(replay,views);
  }
  const path=rollerPaths.get(replay),a=path[Math.floor(time)],b=path[Math.ceil(time)],u=time%1;
  return {target:a.target.map((n,k)=>mix(n,b.target[k],u)),width:mix(a.width,b.width,u)};
}
function director(replay,time,actors,drum,shot) {
  if(replay.sideView)return {target:[1.8,1.03,0],width:8.4,sideView:true};
  if(replay.trial)return {target:[.38,.45,0],width:5.2};
  if(shot?.length)return groupCamera(shot.map(s=>actors[s]));
  if(drum && replay.version==="6.0.0")return rollerCamera(replay,time);
  const base=wideCamera(drum),center=[0,0,0];
  let total=0,strongest=0,width=0;
  for(const mark of replay.marks){
    const unit=replay.stepHz?replay.stepHz*.42:1;
    const strength=phase(time,mark.tick-2.4*unit,mark.tick-.9*unit)*(1-phase(time,mark.tick,mark.tick+1.7*unit));
    if(!strength)continue;
    const seats=[...new Set(featuredSeats(replay.frames[mark.tick],mark.tag,replay.frames[mark.tick-1]))];
    if(!seats.length)continue;
    const view=groupCamera(seats.map(seat=>actors[seat]));
    for(let i=0;i<3;i++)center[i]+=view.target[i]*strength;
    width+=view.width*strength;total+=strength;strongest=Math.max(strongest,strength);
  }
  const blend=.83*strongest*phase(time,0,replay.stepHz||2.5);
  const view=total?{target:base.target.map((n,i)=>mix(n,center[i]/total,blend)),width:mix(base.width,width/total,blend)}:base;
  if(!drum || !replay.stepHz || !replay.standings?.length || !(Number(replay.version?.split(".")[0])>=5))return view;
  const lock=phase(time,replay.ticks-1.6*replay.stepHz,replay.ticks-.65*replay.stepHz);
  if(!lock)return view;
  const pair=replay.standings.slice(0,2).map(s=>actors[s.seat]);
  // Track the runner-up's last position even on the first frame after elimination.
  const final=groupCamera(pair);
  const dy=Math.abs(pair[0].y-pair[1].y),dz=Math.abs(pair[0].z-pair[1].z);
  const finalWidth=Math.max(11,Math.hypot(pair[0].x-pair[1].x,dz)+6,(dy*.8+dz*.65+5)*16/9);
  return {target:view.target.map((n,i)=>mix(n,final.target[i],lock)),width:mix(view.width,finalWidth,lock)};

}
const contactTracks=new WeakMap();
function tracksFor(replay){
  if(contactTracks.has(replay))return contactTracks.get(replay);
  const broken=new Map(),flights=new Map(),pending=new Map();
  for(const f of replay.frames)for(const e of f.events){
    if(e.type==="break" || (e.type==="ice" && e.left===0)){
      const id=e.tile??e.layer*91+e.index;
      broken.set(id,{tick:f.tick,angle:f.drumAngle||0});
    }
    if(e.type==="jump"||e.type==="dive")pending.set(e.seat,f.tick);
    if(e.type==="land" && pending.has(e.seat)){
      const p=f.players[e.seat];
      const spans=flights.get(e.seat)||[];
      spans.push({start:pending.get(e.seat),end:f.tick,point:[p.x,p.y,p.z]});
      flights.set(e.seat,spans);pending.delete(e.seat);
    }
    if(e.type==="out")pending.delete(e.seat);
  }
  const result={broken,flights};contactTracks.set(replay,result);return result;
}
const cellIndex=new Map(cells.map(([q,r],i)=>[q+","+r,i]));
function shadowFloor(x,y,z,frame,angle){
  let rawR=z/1.5;
  if(frame.mode==="roller"){
    const radius=1.5/(2*Math.sin(Math.PI/11));
    if(Math.abs(z)>radius)return null;
    const azimuth=Math.asin(z/radius);
    const r=Math.round((azimuth-angle)*11/TAU);
    const row=((r+5)%11+11)%11-5;
    const idx=cellIndex.get(Math.round(x/Math.sqrt(3)-row*.5)+","+row);
    const h=radius*Math.cos(azimuth);
    return idx!==undefined && +frame.tiles[0][idx] && h<=y+.09?h:null;
  }
  const rawQ=x/Math.sqrt(3)-rawR*.5;
  let q=Math.round(rawQ),r=Math.round(rawR),s=Math.round(-rawQ-rawR);
  const eq=Math.abs(q-rawQ),er=Math.abs(r-rawR),es=Math.abs(s+rawQ+rawR);
  if(eq>er&&eq>es)q=-r-s;else if(er>es)r=-q-s;
  const idx=cellIndex.get(q+","+r);
  if(idx!==undefined)for(let layer=2;layer>=0;layer--)if(+frame.tiles[layer][idx]&&layer*H<=y+.09)return layer*H;
  return null;
}
function physicalActor(p,old,u,time,tracks,f,prev){
  const between=(a,b)=>u===1?b:u===0?a:mix(a,b,u);
  const val=k=>between(old[k],p[k]);
  const x=val("x"),y=val("y"),z=val("z"),yaw=val("yaw");
  const feet=p.feet.map((foot,i)=>foot.map((v,k)=>between(old.feet[i][k],v)));
  const grounded=u<1?old.grounded:p.grounded;
  const floor=shadowFloor(x,y,z,u<1?prev:f,mix(prev.drumAngle||0,f.drumAngle||0,u));
  const weighted = p.jumpAge !== undefined;
  const poseArm = body => body.held?-1.1:body.stagger?-.9:body.prone?-1.15:
    body.jumpAge>=0?.75*Math.exp(-body.jumpAge/7)-.58*Math.sin(Math.PI*clamp(body.jumpAge/45)):
    .38*body.brake-.55*body.compression;
  return {seat:p.seat,bot:p.bot,x,y,z,yaw,tilt:-mix(old.lean[0],p.lean[0],u),
    roll:-mix(old.lean[1],p.lean[1],u),feet,support:u<1?old.support:p.support,
    pitch:0,squash:weighted?1-.12*val("compression"):1,leg:Math.sin(val("stride"))*Math.min(.7,Math.hypot(val("vx"),val("vz"))*.25),
    arm:weighted?between(poseArm(old),poseArm(p)):p.held?-1.1:p.stagger?-.9:p.prone?-.65:0,visible:u<1?old.alive:p.alive,
    hip:weighted?.55:0,
    falling:!grounded && val("vy")<-.25,source:old.layer,layer:p.layer,
    landing:tracks.flights.get(p.seat)?.find(s=>time>=s.start && time<s.end)?.point||null,
    shadow:[x,(floor??y)+.014,z],shadowVisible:floor!==null,air:grounded?0:Math.max(0,y-(floor??y))};
}
const broadcastDirection = [4.6,12.5,15].map(v=>v/Math.hypot(4.6,12.5,15));
// Distance from a tile to the player's silhouette in the orthographic camera.
function drumWallOpacity(x,y,z,actor,eye) {
  const dx=x-actor.x, dy=y-actor.y, dz=z-actor.z;
  const depth=dx*eye[0]+dy*eye[1]+dz*eye[2];
  const height=Math.max(.12,Math.min(1.55,(dy-depth*eye[1])/Math.max(.001,1-eye[1]**2)));
  const front=depth-height*eye[1];
  if(front<=.35)return 1;
  const distance=Math.hypot(dx-front*eye[0],dy-height-front*eye[1],dz-front*eye[2]);
  return 1-.86*(1-phase(distance,.9,1.6))*phase(front,.35,1);
}
export function sample(replay,time,shot=null,eye=broadcastDirection) {
  time=Math.min(replay.ticks,Math.max(0,time));
  const i=Math.ceil(time),f=replay.frames[i],prev=replay.frames[Math.max(0,i-1)],u=i===0?1:1+time-i;
  const drum=replay.mode==="roller"||f.mode==="roller";
  const physical=!!replay.stepHz;
  const tracks=physical?tracksFor(replay):null;
  const actors=f.players.map(p=>physical?physicalActor(p,prev.players[p.seat],u,time,tracks,f,prev):actor(replay,f,prev,p,u,time,drum));
  const drumCutaway=drum && physical && Number(replay.version?.split(".")[0])>=4;
  const tiles=[];
  // A legacy tick covers an entire move; a physics tick only samples an ongoing fall.
  const cutawayStrength=physical?1:phase(u,0,.22);
  for(let layer=0;layer<3;layer++)for(let j=0;j<cells.length;j++){
    const old=+prev.tiles[layer][j],next=+f.tiles[layer][j];
    const broken=tracks?.broken.get(layer*91+j);
    const elapsed=broken?(time-broken.tick)/replay.stepHz:-1;
    const debris=physical && elapsed>=0 && elapsed<.46;
    if(!old&&!next&&!debris)continue;
    const [q,r]=cells[j];
    let [x,y,z,tilt]=surface(q,r,layer,time,drum);
    if(physical && drum){
      tilt=r*TAU/11+(debris?broken.angle:mix(prev.drumAngle,f.drumAngle,u));
      const radius=1.5/(2*Math.sin(Math.PI/11));
      y=radius*Math.cos(tilt);z=radius*Math.sin(tilt);
      if(debris){const speed=f.drumSpeed??.40;z+=speed*y*elapsed;y-=speed*radius*Math.sin(tilt)*elapsed;}
    }
    if(physical && broken && elapsed>=.46)continue;
    const fall=physical?0:!next?phase(u,.12,.92):0;
    if(fall>=1)continue;
    const crack=u<.48?old:next||old;
    let opacity=1;
    for(const a of actors){
      if(drumCutaway && a.visible && !a.support.includes(j)){
        opacity=Math.min(opacity,drumWallOpacity(x,y,z,a,eye));
      }
      if(!a.visible||!a.falling||(physical?y<a.y-.05:layer<=a.layer))continue;
      const separation=Math.hypot(x-a.x,z-a.z);
      const cutaway=1-phase(separation,2.5,5);
      opacity=Math.min(opacity,1-.83*cutaway*cutawayStrength);
    }
    tiles.push({id:layer*91+j,layer,x,y:y-fall*1.65-(debris?7.5*elapsed*elapsed:0),z,tilt:tilt+fall*.33+(debris?.9*elapsed:0),
      scale:debris?1-phase(elapsed,.04,.46)*.97:1-fall*.96,state:crack||1,opacity:debris?opacity*.55:opacity,ice:f.mode==="ice"&&layer===1});
  }
  return {time,drum,actors,tiles,camera:director(replay,time,actors,drum,shot)};
}
export function soundsBetween(replay,start,end){
  const sounds=[];
  for(let i=Math.max(1,Math.floor(start)+1);i<=Math.min(replay.ticks,Math.ceil(end));i++){
    const f=replay.frames[i],prev=replay.frames[i-1];
    if(replay.stepHz){
      const kinds={jump:"jump",dive:"jump",collision:"land",land:"land",break:"crack",grab:"grab",plant:"step",fall:"fall"};
      if(i>start&&i<=end)for(const sound of new Set(f.events.map(e=>kinds[e.type]).filter(Boolean)))sounds.push({time:i,sound});
      continue;
    }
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
