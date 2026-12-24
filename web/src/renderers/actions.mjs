// Index successful referee events once per replay. Scrubbing never counts future inputs.
const logs=new WeakMap();
export function actionsThrough(replay,tick){
  if(!logs.has(replay)){
    const table=replay.frames[0].players.map(()=>({jump:[],dive:[],collision:[],grab:[],recover:[]}));
    for(const f of replay.frames) for(const e of f.events){
      if(e.type==="collision"){
        for(const i of e.seats)table[i].collision.push(f.tick);
      }else if(["jump","dive","grab","recover"].includes(e.type)){
        table[e.seat][e.type].push(f.tick);
      }
    }
    logs.set(replay,table);
  }
  function count(list){
    let lo=0,hi=list.length;
    while(lo<hi){
      const mid=(hi+lo)>>1;
      if(list[mid]<=tick)lo=mid+1;
      else hi=mid;
    }
    return lo;
  }
  return logs.get(replay).map(row=>Object.fromEntries(Object.entries(row).map(([key,list])=>[key,count(list)])));
}
