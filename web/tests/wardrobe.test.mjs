// From the repository root after npm ci in web:
// node --experimental-strip-types --test web/tests/wardrobe.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {GLTFLoader} from "three/examples/jsm/loaders/GLTFLoader.js";
import {dressModel} from "../src/renderers/wardrobe.ts";
import {paintSeat} from "../src/renderers/seatBadge.ts";

const free = "免费选手", guest = "特邀嘉宾";
const head = model => model.getObjectByName("head").geometry;
const colors = model => head(model).getAttribute("color").array;
for (const [id,model,tag] of [
  ["gpt_free","deepseek",free], ["gemini_free","fable",free],
  ["gpt","sol",guest], ["gpt","qwen",guest], ["gemini","qwen",guest],
]) {
  test(id+" dresses only its own instance of the archived GLB",async()=>{
    const bytes = await readFile(new URL("../public/characters/"+model+".glb",import.meta.url));
    const {scene} = await new GLTFLoader().parseAsync(
      bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),"");
    const original = colors(scene).slice();
    const outfit = dressModel(scene,{id,model,tag},true);
    assert.deepEqual(outfit.model.scale.toArray(),[1.34,1.4,1.34]);
    assert.notDeepEqual(colors(outfit.model),original);
    assert.deepEqual(colors(scene),original);
    for (const other of [{id,model,tag:"陪练"},{id:"other",model,tag},{id,model:"custom",tag}]) {
      assert.equal(head(dressModel(scene,other,true).model),head(scene));
    }
    const legacy = dressModel(scene,undefined,false);
    assert.deepEqual(legacy.model.scale.toArray(),[1.57,1.57,1.57]);
    assert.equal(head(legacy.model),head(scene));
    let releases = 0;
    head(outfit.model).addEventListener("dispose",()=>releases++);
    head(scene).addEventListener("dispose",()=>assert.fail("disposed shared mesh"));
    outfit.dispose();
    legacy.dispose();
    assert.equal(releases,1);
  });
}

test("the star follows the archived guest tag, independent of seat and display name",()=>{
  for (const tag of [guest,free,"陪练",undefined]) {
    const lines=[],numbers=[];
    const ctx={beginPath(){},roundRect(){},fill(){},fillRect(){},
      lineTo(x,y){lines.push([x,y])},fillText(text){numbers.push(text)}};
    paintSeat(ctx,5,{id:"gpt",name:"GPT",tag,color:"#333"});
    assert.equal(lines.length,tag===guest?10:0);
    assert.deepEqual(numbers,["06"]);
  }
});
