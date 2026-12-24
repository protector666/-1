import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {actionsThrough} from "../web/src/renderers/actions.mjs";
import {commentary} from "../web/src/renderers/commentary.mjs";
import {sample} from "../web/src/renderers/timeline.mjs";

function replay(season,match){
  const path="../games/arcade/hex-a-gone/results/seasons/"+season+"/replays/match-000"+match+".json.gz";
  return JSON.parse(gunzipSync(readFileSync(new URL(path,import.meta.url))));
}

const roller=replay("e6abf62c766bed1a14af",2);
test("roller 002 counts both sides of contact and completed recoveries, including after rewind",()=>{
  const before=actionsThrough(roller,585);
  const impact=actionsThrough(roller,586);
  const saved=actionsThrough(roller,609);
  for(const seat of [5,6]){
    assert.equal(impact[seat].collision,before[seat].collision+1);
    assert.equal(actionsThrough(roller,608)[seat].recover,impact[seat].recover);
    assert.equal(saved[seat].recover,impact[seat].recover+1);
  }
  assert.deepEqual(actionsThrough(roller,585),before);
  const {captions}=commentary(roller);
  assert.match(captions.find(c=>c.tick===586).line,/06.*07.*相撞/);
  assert.match(captions.find(c=>c.tick===609).line,/06.*07.*同时救步站稳/);
});

test("v6 roller director includes all surviving runners and keeps zoom continuous",()=>{
  let prior;
  for(const frame of roller.frames){
    const {target,width}=sample(roller,frame.tick).camera;
    assert.ok([...target,width].every(Number.isFinite));
    if(prior)assert.ok(Math.abs(prior-width)<=.110001);
    prior=width;
    for(const p of frame.players.filter(p=>p.alive)){
      const dx=p.x-target[0],dz=p.z-target[2];
      assert.ok(Math.abs(dx*.956-dz*.293)+.6<width/2);
      for(const h of [0,2.25]){
        const v=(p.y+h-target[1])*.782-(dx*.293+dz*.956)*.623;
        assert.ok(Math.abs(v)<width*9/32);
      }
    }
  }
});

test("ice 004 removes exhausted support on the first break, without retiming v5",()=>{
  const v5=replay("f465241f84f029cbe2bd",4);
  const v6=replay("1c9fa77a20a52245722a",4);
  const firstBreak=r=>r.frames.find(f=>f.events.some(e=>e.type==="ice" && e.left===0));
  assert.equal(firstBreak(v5).tick,641);
  assert.equal(firstBreak(v6).tick,221);
  assert.ok(v6.frames[220].iceRemaining[141]>0);
  assert.equal(v6.frames[221].iceRemaining[141],undefined);
  assert.ok(v6.frames[221].players.every(p=>!p.alive || !p.support.includes(141)));
});

test("grab 001 distinguishes successful grabs from their targets",()=>{
  const grab=replay("976819a0183595e65fad",1);
  for(const [tick,actor,target] of [[202,3,7],[280,7,3]]){
    const before=actionsThrough(grab,tick-1),after=actionsThrough(grab,tick);
    assert.equal(after[actor].grab,before[actor].grab+1);
    assert.equal(after[target].grab,before[target].grab);
  }
});
