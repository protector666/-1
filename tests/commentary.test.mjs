import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {gunzipSync} from "node:zlib";
import {commentary,markerText} from "../web/src/renderers/commentary.mjs";
function match(key,n){
  return JSON.parse(gunzipSync(fs.readFileSync(new URL("../games/arcade/hex-a-gone/results/seasons/"+key+"/replays/match-000"+n+".json.gz",import.meta.url))));
}
test("same active jump is explained once per verdict in v4/v5, without rewriting events",()=>{
  for(const key of ["b544d98515525cfc4f65","7d8d4798343bcea7e3ab"]){
    const r=match(key,4);
    const before=JSON.stringify(r.frames[100]);
    const {feed}=commentary(r);
    assert.match(feed.find(c=>c.tick===100&&c.seat===0).line,/主动起跳/);
    assert.equal(markerText(r,{tick:100,tag:"救步踩空"}),"主动离地");
    assert.equal(JSON.stringify(r.frames[100]),before);
    assert.ok(feed.some(c=>c.tag==="救步踩空"));
  }
});
test("actual last survivor, shared support and elimination heights",()=>{
  const {feed,captions}=commentary(match("eeb0cf2022f980307d06",3));
  assert.ok(feed.some(c=>c.tick===340&&c.line.includes("救步站稳")));
  assert.ok(feed.some(c=>c.tick===355&&/04.*07.*失去支撑/.test(c.line)));
  assert.match(captions.at(-1).line,/07.*4.3.*04.*3.58/);
  assert.match(commentary(match("39b361106356ad42701f",3)).captions.at(-1).line,/05.*4.3.*06.*2.45/);
  assert.match(commentary(match("25488c9ab5511bf72ea2",2)).captions.at(-1).line,/53 比 42/);
});

test("rolling final keeps both contestants within the 16:9 broadcast frame",async()=>{
  const {sample}=await import("../web/src/renderers/timeline.mjs");
  const r=match("39b361106356ad42701f",3);
  for(let t=225;t<=256;t+=.5){
    const {actors,camera}=sample(r,t);
    const [x,y,z]=camera.target;
    for (const {seat} of r.standings.slice(0,2)) {
      const a=actors[seat];
      for (const h of [0,2.15]){
        const depth=(a.x-x)*.293+(a.z-z)*.956;
        assert.ok(Math.abs((a.y+h-y)*.782-depth*.623)<camera.width*9/32);
        assert.ok(Math.abs((a.x-x)*.956-(a.z-z)*.293)<camera.width/2);
      }
    }
  }
});
