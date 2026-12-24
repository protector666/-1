import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {gunzipSync} from "node:zlib";
import {sample,soundsBetween,wideCamera} from "../web/src/renderers/timeline.mjs";

const folder=new URL("../games/arcade/hex-a-gone/results/seasons/",import.meta.url);
const read=url=>JSON.parse(fs.existsSync(url)?fs.readFileSync(url,"utf8"):gunzipSync(fs.readFileSync(new URL(url.href+".gz"))).toString("utf8"));
const legacy=read(new URL("f2b4744544093d567f2b/replays/match-0057.json",folder));
test("v3 replays sample the recorded body and independent foot positions",()=>{
  const {adjacent,gap}=read(new URL("../web/public/trials/contact.json",import.meta.url));
  for(const r of [adjacent,gap]){
    const t=42,actual=r.frames[t].players[0],next=r.frames[t+1].players[0];
    const a=sample(r,t).actors[0],b=sample(r,t+.5).actors[0];
    assert.equal(a.x,actual.x);assert.equal(a.y,actual.y);
    assert.deepEqual(a.feet,actual.feet);
    assert(Math.abs(b.x-(actual.x+next.x)/2)<1e-9);
  }
  assert(sample(adjacent,120).actors[0].y>-.01 && sample(gap,120).actors[0].y<-3);
});
test("006: the overlying tile stays transparent throughout the fall between physics ticks", () => {
  const replay = read(new URL("c683d83d7cdadfc2aaf3/replays/match-0006.json", folder));
  const overlyingTile = tick => sample(replay, tick).tiles.find(tile => tile.id === 175);
  for (let frame = 0; frame <= 24; frame++) {
    const tick = 850 + frame * 60 / 144;
    assert(overlyingTile(tick).opacity < .2, `tile obscures seat 01 at tick ${tick}`);
  }
  assert.equal(overlyingTile(873).opacity, 1);
});
test("roller 003: the near drum wall reveals both contenders on their shared tile", () => {
  const replay = read(new URL("eeb0cf2022f980307d06/replays/match-0003.json", folder));
  for (const tick of [339.5, 340, 340.5]) {
    const scene = sample(replay, tick);
    assert(scene.actors[3].support.includes(47) && scene.actors[6].support.includes(47));
    assert(scene.tiles.find(t => t.id === 73).opacity < .3);
    assert.equal(scene.tiles.find(t => t.id === 47).opacity, 1);
  }
  const opposite = sample(replay, 340, null, [0,0,-1]);
  assert.equal(opposite.tiles.find(t => t.id === 73).opacity, 1);
});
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
