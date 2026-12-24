// One event vocabulary for the web player and the film. Never alter a stored verdict.
const cache = new WeakMap();
const number = seat => String(seat + 1).padStart(2, "0") + " 号";
const floors = ["底层","中层","顶层"];
const height = p => p.y.toFixed(2) + " m";
function finish(r, f) {
  const [a,b] = r.standings, name = number(a.seat);
  const winner = f.players[a.seat], next = f.players[b.seat];
  if (!winner.alive || next.alive) {
    const prefix = next.alive ? "时间到" : "同时出局";
    const why = winner.layer !== next.layer ? "楼层更高" :
      a.tiles !== b.tiles ? "踩砖数 " + a.tiles + " 比 " + b.tiles : "按预定顺序胜出";
    return prefix + " · " + name + " " + why;
  }
  if (next.out === f.tick && ["void","rotation"].includes(next.reason)) {
    const limit = r.mode === "roller" ? "−4.3" : "−2.2";
    return number(b.seat) + " 先跌破 " + limit + " m 线 · " + name + " 仍在 " + height(winner);
  }
  return name + " 最后存活";
}

export function commentary(r) {
  if (cache.has(r)) return cache.get(r);
  const feed=[], captions=[], planted=new Set(), flight=new Map();
  let until=0, priority=0;
  for (const f of r.frames) {
    const t=f.tick, prev=r.frames[Math.max(0,t-1)];
    const entries=[];
    const add=(line,weight,tag,seat)=>entries.push({tick:t,line,weight,tag,seat});
    for (const e of f.events) {
      const i=e.seat, p=f.players[i], who=number(i);
      if(e.type==="out") add(who+" 已淘汰",5,"淘汰",i);
      if(e.type==="fall" && e.to>=0) add(who+" 落入"+floors[e.to],3,"穿层坠落",i);
      if(!r.stepHz) continue;
      if(e.type==="collision"){
        const plant=f.events.find(h=>h.type==="plant"&&e.seats.includes(h.seat));
        const detail=plant?" · "+number(plant.seat)+" 伸脚踩住 "+plant.tile+" 号砖":"";
        add(e.seats.map(number).join(" 与 ")+" 相撞"+detail,e.impulse>.4?6:3,"身体碰撞",plant?.seat??e.seats[0]);
      }
      if(e.type==="grab") add(who+" 抓住 "+number(e.target),4,"短抓争砖",i);
      if(e.type==="imbalance"){
        planted.delete(i);
        const hit=f.events.find(h=>h.type==="collision"&&h.seats.includes(i));
        add((hit?hit.seats.map(number).join(" 与 ")+" 相撞 · ":"")+who+" 失衡",hit?5:1,"边缘失衡",i);
      }
      if(e.type==="plant"){
        planted.add(i);
        add(who+" 伸脚踩住 "+e.tile+" 号砖",2,"救步落脚",i);
      }
      if(e.type==="recover") add(who+" 救步站稳",4,"救步成功",i);
      if(e.type==="jump"||e.type==="dive"){
        flight.set(i,e.type);
        if(prev.players[i].stagger) add(who+(e.type==="jump"?" 主动起跳":" 主动飞扑"),4,"主动离地",i);
      }
      if(e.type==="land"){
        if(flight.has(i)) add(who+" 落在 "+e.tile+" 号砖",1,"落地",i);
        flight.delete(i);
      }
      if(["depart","miss","unsteady"].includes(e.type)){
        // v3/v4 miss meant the timer expired, including intentional takeoffs.
        if(e.type==="depart" || (e.type==="miss" && (p.jumpAge>=0 || flight.has(i)))){
          const dive=e.dive||flight.get(i)==="dive";
          add(who+(e.planted||planted.has(i)?" 踩稳前":" 救步中")+(dive?"主动飞扑":"主动起跳"),4,"主动离地",i);
        }else if(e.type==="unsteady"||planted.has(i)||p.grounded)
          add(who+" 触砖后未站稳",3,"救步未稳",i);
        else add(who+" 救步踩空",3,"救步踩空",i);
      }
      if(e.type==="break" || (e.type==="ice" && e.left===0)){
        const id=e.tile??e.layer*91+e.index;
        const lost=prev.players.filter(q=>q.alive&&q.support?.includes(id)&&
          !f.players[q.seat].grounded && !flight.has(q.seat));
        if(lost.length) add(id+" 号"+(e.type==="ice"?"薄冰":"砖")+"破碎 · "+
          lost.map(q=>number(q.seat)).join("、")+" 失去支撑",lost.length>1?6:3,"失去支撑",lost[0].seat);
      }
    }
    const saved=f.events.filter(e=>e.type==="recover");
    if(saved.length>=2) add(saved.map(e=>number(e.seat)).join("、")+" 同时救步站稳",7,"救步成功",saved[0].seat);
    if(r.stepHz && t===r.ticks && r.standings?.length>=2)
      add(finish(r,f),10,"终局定格",r.standings[0].seat);
    entries.sort((a,b)=>a.weight-b.weight);
    feed.push(...entries);
    const top=entries.at(-1);
    const recent=captions.at(-1);
    const resolved=top?.tag==="救步成功" && recent?.seat===top.seat && recent.tag==="身体碰撞";
    if(top && r.stepHz && top.weight>=2 && (t>=until || top.weight>priority || resolved)){
      const last=captions.at(-1);
      if(last && last.end>t) last.end=t;
      priority=top.weight;
      until=t+Math.round(r.stepHz*.9);
      captions.push({...top,end:until});
    }
  }
  const result={feed,captions};
  cache.set(r,result);
  return result;
}

export function markerText(r,mark){
  if(mark.tag!=="救步踩空" || !r.stepHz) return mark.tag;
  return commentary(r).feed.find(e=>e.tick===mark.tick&&
    ["主动离地","救步未稳","救步踩空"].includes(e.tag))?.tag??mark.tag;
}
