// Build one self-contained comparison. All standings, actors and geometry come from the archive.
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import assert from "node:assert/strict";
import {build} from "esbuild";
const here=fileURLToPath(new URL(".",import.meta.url));
const base=path.resolve(here,"../../games/arcade/hex-a-gone/results/seasons");
const assets={};
const cases=[
  {label:"滚筒",match:2,mode:"roller",keys:["0f082400ec4de78534a3","e6abf62c766bed1a14af"],
    notes:["0.40 rad/s  ·  58 帧消失","0.23 rad/s  ·  300 帧消失"],
    cues:[[188,"旧版终局"],[301,"出生砖破碎"],[586,"双人相撞"],[609,"同时救稳"],[931,"新版终局"]]},
  {label:"薄冰",match:4,mode:"ice",keys:["f465241f84f029cbe2bd","1c9fa77a20a52245722a"],
    notes:["损伤阈值  10 / 20 / 30","损伤阈值  4 / 8 / 12"],
    cues:[[221,"新版首次碎冰"],[641,"旧版首次碎冰"],[934,"中层对照"],[1591,"新版终局"],[1800,"旧版到时"]]},
  {label:"抓人",match:1,mode:"grab",keys:["177c92504729e72de5cf","976819a0183595e65fad"],
    notes:["原阵容  ·  02 / 06 号截岛豆","试赛  ·  03 / 07 号探路豆，04 / 08 号抢拍豆"],
    cues:[[202,"04 号抓取"],[224,"02 号抓取"],[280,"08 号反抓"],[322,"再次交手"],[1450,"本场结果"]]},
];
for(const trial of cases){
  let first;
  trial.data=trial.keys.map(key=>{
    const root=path.join(base,key);
    const raw=fs.readFileSync(path.join(root,"replays","match-000"+trial.match+".json.gz"));
    const r=JSON.parse(gunzipSync(raw));
    assert.equal(r.mode,trial.mode);
    assert.equal(r.seed,4101);
    assert.equal(r.stepHz,60);
    if(first && r.mode!=="grab")assert.deepEqual(r.seats,first.seats);
    if(first)assert.deepEqual(r.frames[0].players.map(p=>[p.x,p.y,p.z,p.phase]),first.frames[0].players.map(p=>[p.x,p.y,p.z,p.phase]));
    first=r;
    for(const c of Object.values(r.characters)){
      const glb=fs.readFileSync(path.join(root,"models",c.asset));
      assert.equal(createHash("sha256").update(glb).digest("hex")+".glb",c.asset);
      assets[c.asset]=glb.toString("base64");
    }
    return raw.toString("base64");
  });
}
const js=await build({entryPoints:[path.join(here,"player.js")],bundle:true,minify:true,format:"iife",write:false});
const template=fs.readFileSync(path.join(here,"index.html"),"utf8");
const credits=["../public/characters/LICENSE.txt","../node_modules/three/LICENSE"].map(f=>fs.readFileSync(path.join(here,f),"utf8"));
const page=template.replace("/*__DATA__*/",()=>JSON.stringify({cases,assets,credits}).replaceAll("<","\\u003c"))
  .replace("/*__PLAYER__*/",()=>js.outputFiles[0].text.replaceAll("</script","<\\/script"));
fs.writeFileSync(path.resolve(here,"../public/films/v6-duel.html"),page);
