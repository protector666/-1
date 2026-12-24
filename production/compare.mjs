// Actual seats, seed and time windows of the archived EP01 control matches.
import fs from "node:fs";
import {gunzipSync} from "node:zlib";
import pathModule from "node:path";
import {modelNames,sample, soundsBetween} from "../web/src/renderers/timeline.mjs";
import assert from "node:assert/strict";
const path="games/arcade/hex-a-gone/results/seasons";
const load=(season,n)=>JSON.parse(gunzipSync(fs.readFileSync(path+"/"+season+"/replays/match-000"+n+".json.gz")));
const bridge=[load("b544d98515525cfc4f65",4),load("7d8d4798343bcea7e3ab",4)];
const drum=[load("eeb0cf2022f980307d06",3),load("39b361106356ad42701f",3)];
for(const [a,b] of [bridge,drum]){
  assert.deepEqual(a.seats,b.seats);
  assert.equal(a.seed,b.seed);
}
assert.deepEqual(bridge[0].frames.map(f=>f.players),bridge[1].frames.map(f=>f.players));
for(const [lane,tick,type,seat] of [[0,165,"land",3],[0,190,"jump",3],[0,340,"recover",3],[0,401,"out",6],
    [1,192,"out",3],[1,256,"out",4]]) {
  assert(drum[lane].frames[tick].events.some(e=>e.type===type && e.seat===seat));
}
assert.equal(bridge[0].frames[100].events[0].type,"miss");
assert.equal(bridge[1].frames[100].events[0].type,"depart");
assert.deepEqual(drum.map(r=>r.standings[0].seat),[3,5]);
const fps=60;
for(const i of [0,1]){
  const frames=[], sounds=[], cuts=[];
  function clip(r,start,end,view){
    const offset=frames.length;
    cuts.push({offset,start,end});
    for(let t=start;t<=end;t+=.5){
      const frame=sample(r,t,null,[0,.132,.991]);
      const {target,width}=view(frame,t);
      frame.camera={target,width,sideView:true};
      // Side cutaway through the foreground arc. Keep load-bearing bricks.
      const loaded=new Set(frame.actors.filter(a=>a.visible).flatMap(a=>a.support));
      frame.tiles=frame.tiles.filter(brick=>frame.drum?brick.z<.68||loaded.has(brick.id):brick.layer===2);
      frames.push(frame);
    }
    for(const e of soundsBetween(r,start,end)) sounds.push({sound:e.sound,at:(offset+2*(e.time-start))/fps});
  }
  clip(bridge[i],64,148,()=>({target:[-3.88,7.26,-2.6],width:5.8}));
  clip(drum[i],120,206,({actors})=>{
    const a=actors[3];
    return {target:[a.x,Math.max(-1.9,Math.min(1.4,a.y+.8)),a.z],width:8.2};
  });
  const r=drum[i];
  clip(r,r.ticks-94,r.ticks,({actors},t)=>{
    const a=actors[i?4:3],b=actors[i?5:6];
    return {target:[(a.x+b.x)/2,(a.y+b.y)/2+.65,(a.z+b.z)/2],width:i?8.8:5.9};
  });
  const dest=".cache/compare-v5/"+i;
  fs.mkdirSync(dest,{recursive:true});
  const models=Object.fromEntries(Object.entries(modelNames).map(([bot,name])=>[bot,pathModule.resolve("web/public/characters",name+".glb")]));
  fs.writeFileSync(dest+"/poses.json",JSON.stringify({models,fps,frames,sounds,cuts,resolution:[952,780]}));
}
