import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {sample,soundsBetween,wideCamera} from "../web/src/renderers/timeline.mjs";

const folder=new URL("../games/arcade/hex-a-gone/results/seasons/",import.meta.url);
const read=url=>JSON.parse(fs.readFileSync(url,"utf8"));
const legacy=read(new URL("f2b4744544093d567f2b/replays/match-0057.json",folder));
test("opening frame includes the full bridge, lower floor and seat labels",()=>{
  const replay=read(new URL("638ef2d119319c9ee17c/replays/match-0050.json",folder));
  const opening=sample(replay,0);
  assert.deepEqual(opening.camera,wideCamera(false));
  const {target,width}=opening.camera;
  for(const p of [...opening.actors.map(a=>({...a,y:a.y+2.25})),...opening.tiles]){
    const near=(p.x-target[0])*.293+(p.z-target[2])*.956;
    assert(Math.abs(near*.623-(p.y-target[1])*.782)+.6<width*9/32);
  }
});
test("057: the gap jump has anticipation, a moving shadow and a landing target",()=>{
  const start=sample(legacy,2),mid=sample(legacy,2.5),end=sample(legacy,3);
  const a=mid.actors[0];
  assert(a.air>1 && a.landing);
  assert(a.z>start.actors[0].z && a.z<end.actors[0].z);
  assert(a.y>a.shadow[1]+1);
  assert.equal(end.actors[0].landing,null);
  assert.deepEqual(sample(legacy,2.5),mid);
});
test("057: two contenders remain visible while falling through both floors",()=>{
  for(const time of [48.25,48.65,48.95]){
    const scene=sample(legacy,time,[3,7]);
    assert(scene.actors[3].visible && scene.actors[7].visible);
    assert(scene.actors[3].falling && scene.actors[7].falling);
    assert(scene.tiles.some(tile=>tile.opacity<1));
    assert(scene.camera.width>=14);
  }
  assert.equal(sample(legacy,49).actors[3].visible,false);
  assert.equal(sample(legacy,49).actors[7].visible,false);
  assert(soundsBetween(legacy,48,49).some(c=>c.sound==="fall"));
});
test("each archived mode produces finite transforms and matches settled positions",()=>{
  for(const season of fs.readdirSync(folder)){
    const picks=read(new URL(season+"/replays.json",folder));
    const replay=read(new URL(season+"/replays/"+picks[0].id+".json",folder));
    for(const tick of [0,1,Math.floor(replay.ticks/2),replay.ticks]){
      const s=sample(replay,tick);
      assert(s.tiles.every(t=>Object.values(t).every(v=>typeof v!=="number"||Number.isFinite(v))));
      assert.deepEqual(s.actors.filter(a=>a.visible).map(a=>a.seat),replay.frames[tick].players.filter(p=>p.alive).map(p=>p.seat));
      assert(s.actors.every(a=>[a.x,a.y,a.z,a.yaw,a.pitch].every(Number.isFinite)));
    }
  }
});
