// node --experimental-strip-types --test web/tests/*.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {Box3} from "three";
import {athletes,deskPalette,helmets} from "../src/renderers/s4Cast.ts";
import {buildOutfit} from "../src/renderers/relayModels.ts";
import {dressModel} from "../src/renderers/wardrobe.ts";

function match(ids,seed=42) {
  const characters={};
  for(const id of ids){
    const model=athletes[id]?.base??"deepseek";
    const tag=id==="gpt"||id==="gemini"?"特邀嘉宾":athletes[id]?"免费选手":"陪练";
    characters[id]={id,name:"匿名",model,asset:model+".glb",color:"#000000",tag};
  }
  return {id:"match-0010",seed,characters,frames:[{players:ids.map((bot,seat)=>({bot,seat}))}]};
}
const style=replay=>deskPalette(replay,"EP01-S4","/assets/sol.glb","/assets/qwen.glb");

test("S4 maps known identities, never the shared display names or seat numbers",()=>{
  const replay=match(Object.keys(athletes));
  const source=structuredClone(replay);
  const styled=style(replay);
  assert.deepEqual(replay,source);
  assert.deepEqual(Object.fromEntries(Object.values(styled).map(c=>[c.id,c.outfit??c.model])),{
    deepseek:"deepseek",qwen:"jade",claude:"fable",gpt_free:"sol",doubao:"pepper",grok:"bolt",
    kimi:"eclipse",gemini_free:"prism",gpt:"qwen",gemini:"aurora",
  });
  assert.equal(style(match(["gpt_free"])).gpt_free.modelUrl,"/assets/sol.glb");
  assert.equal(style(match(["gpt"])).gpt.modelUrl,"/assets/qwen.glb");
  assert.equal(styled.claude.modelUrl,"/skin/fable.glb");
  replay.frames[0].players.reverse();
  assert.deepEqual(style(replay),styled);
});

test("supplied Gemini GLBs override both relay costumes without changing the archive",()=>{
  const replay=match(["gemini","gemini_free"]);
  const urls={gemini:"/assets/gemini_carbon.glb",gemini_free:"/assets/gemini_hydrogen.glb"};
  const before=structuredClone(replay);
  const entries=deskPalette(replay,"EP01-S4","sol","qwen",urls);
  for(const [id,model] of [["gemini","gemini_carbon"],["gemini_free","gemini_hydrogen"]]){
    assert.equal(entries[id].model,model);
    assert.equal(entries[id].modelUrl,urls[id]);
    assert.equal(entries[id].outfit,undefined);
    assert.equal(entries[id].tag,replay.characters[id].tag);
  }
  assert.deepEqual(replay,before);
});

test("other editions, custom entries and a wrong role keep the archive skin",()=>{
  const replay=match(["gpt","gemini","mask_b"]);
  for(const edition of ["EP01-S1","EP01-S2","EP01-S3","EP01-S5"]){
    const palette=deskPalette(replay,edition,"unused");
    for(const [id,ch] of Object.entries(replay.characters))
      assert.deepEqual(palette[id],{...ch,modelUrl:"/skin/"+ch.asset});
  }
  replay.characters.gpt.model="custom";
  replay.characters.gemini.tag="免费选手";
  assert.equal(style(replay).gpt.outfit,undefined);
  assert.equal(style(replay).gemini.outfit,undefined);
});

test("a full table of coaches draws eight different helmets and replays consistently",()=>{
  const ids=["mask_a","mask_b","random_walker","waiter","hunter","oracle","hopper","edge_conserver"];
  const replay=match(["unused",...ids]);
  replay.frames[0].players.shift();
  const first=style(replay);
  assert.equal(first.unused.outfit,undefined);
  assert.deepEqual(new Set(ids.map(id=>first[id].outfit)),new Set(Object.keys(helmets)));
  assert.deepEqual(style(structuredClone(replay)),first);
  replay.frames[0].players.reverse();
  assert.deepEqual(style(replay),first);
  replay.seed+=1;
  assert.notDeepEqual(style(replay),first);
});

test("all relay models have articulated feet and arms and fit below the badges",()=>{
  const keys=[...Object.values(athletes).map(a=>a.outfit).filter(Boolean),...Object.keys(helmets)];
  assert.equal(new Set(keys).size,14);
  for(const outfit of keys) {
    const template=buildOutfit(outfit);
    const {model,dispose}=dressModel(template,{id:"gpt",model:"sol",tag:"特邀嘉宾",outfit},true);
    model.updateMatrixWorld(true);
    for(const name of ["footA","footB","armA","armB","body","head"]){
      const part=model.getObjectByName(name);
      assert.ok(part?.isMesh,outfit+" "+name);
      assert.equal(part.geometry,template.getObjectByName(name).geometry);
      if(name.startsWith("foot"))assert.ok(Math.abs(new Box3().setFromObject(part).min.y)<1e-6);
    }
    const bounds=new Box3().setFromObject(model);
    assert.ok(bounds.max.y>1.15 && bounds.max.y<1.7,outfit);
    assert.ok(bounds.max.x-bounds.min.x<1.22,outfit);
    dispose();
  }
});
