import * as T from "three";
import type {Character} from "../types";

// The four stock voxel meshes use vertex colours (web/public/characters/CREDITS.md).
// Replace specific fabric and hair swatches, preserving the skin, face and shading.
type Kit = {model: string; tag: string; swatches: Record<string, string>};
const mintGuest: Kit = {
  model:"qwen", tag:"特邀嘉宾",
  swatches:{
    cdb2f0:"65dcbc", a98bdb:"279d86", "8459d8":"077960", b597ec:"e5fff5",
    dccbf6:"acedd6", "6a42c0":"e4ac30", "8e6be8":"058466", "7a4fc8":"066651",
    dadde8:"f6bd46", e8dafb:"fff0ac", e7a8d8:"ffce56", fbf8ff:"fffdf4",
  },
};
const kits: Record<string, Kit> = {
  gpt_free: {
    model: "deepseek", tag: "免费选手",
    swatches: {
      d8e6fc:"66e8a9", b5cbf2:"18b47f", "94b4ee":"0c735c",
      "3159d8":"087963", "2443ae":"075058", "22306e":"123e49", "26357e":"153d49",
      "3e6bf0":"21c59e", "2a55d0":"095554",
    },
  },
  gemini_free: {
    model: "fable", tag: "免费选手",
    swatches: {
      f4aa7c:"e392ee", d9845a:"a044c4", fdcbaa:"ffe0fa", ee6a2c:"7940c1",
      b9533a:"7041c4", "93402c":"462589", a8432f:"553299", "7a4a2c":"362064",
      f5ebdc:"f8f5ff", c99a3e:"793989", "8a4a22":"502278", e0b04e:"ff4287",
    },
  },
  gpt: {
    model: "sol", tag: "特邀嘉宾",
    swatches: {
      d3f2e0:"087b73", a6ddbf:"06485a", "4cb878":"15c8a1", "3dbe78":"079383",
      "2eaf66":"ffaf27", "2e9e5e":"08424c", "1f8a55":"094244",
    },
  },
  gemini: {
    model: "qwen", tag: "特邀嘉宾",
    swatches: {
      cdb2f0:"305ad4", a98bdb:"1f3295", "8459d8":"ffa81c", b597ec:"459bff",
      dccbf6:"acdfff", "6a42c0":"183479", "8e6be8":"193081", "7a4fc8":"193482",
      dadde8:"ffce54", e8dafb:"fff4ca", e7a8d8:"ffb728",
    },
  },
};

export function dressModel(template: T.Group, character: Character | undefined, physical: boolean) {
  const model = template.clone(true);
  // Near-cubic voxels for continuous motion. Keep the original turn-based scale.
  if (physical) model.scale.set(1.34, 1.40, 1.34);
  else model.scale.setScalar(1.57);
  const owned: T.BufferGeometry[] = [];
  const kit = character && !character.outfit && (character.id==="gpt" && character.model==="qwen" ? mintGuest : kits[character.id]);
  if (kit && character.model === kit.model && character.tag === kit.tag) {
    const dye = new Map(Object.entries(kit.swatches).map(([from,to]) => [parseInt(from,16), new T.Color("#"+to)]));
    const source = new T.Color();
    model.traverse(mesh => {
      if (!(mesh instanceof T.Mesh)) return;
      const colors = mesh.geometry.getAttribute("color");
      if (!colors) return;
      // Object3D.clone shares geometry with the cache and other entrants.
      const geometry = mesh.geometry.clone();
      const output = geometry.getAttribute("color");
      for (let i=0; i<colors.count; i++) {
        const tint = dye.get(source.fromBufferAttribute(colors,i).getHex());
        if (tint) output.setXYZ(i,tint.r,tint.g,tint.b);
      }
      owned.push(geometry);
      mesh.geometry = geometry;
    });
  }
  return {model, dispose: () => owned.forEach(geometry => geometry.dispose())};
}
