import type {Character, Palette, Replay} from "../types";

// S4 is a presentation override. Preserve the archived character record for
// reconstruction, other editions and any future custom submissions.
export const athletes = {
  deepseek:    {base:"deepseek", color:"#3762cd"},
  qwen:        {base:"qwen",     color:"#9462d3", outfit:"jade"},
  doubao:      {base:"deepseek", color:"#e35343", outfit:"pepper"},
  grok:        {base:"fable",    color:"#e6a025", outfit:"bolt"},
  claude:      {base:"fable",    color:"#cc6841"},
  kimi:        {base:"sol",      color:"#40488e", outfit:"eclipse"},
  gpt_free:    {base:"deepseek", color:"#32b77a"},
  gemini_free: {base:"fable",    color:"#ed6593", outfit:"prism"},
  gpt:         {base:"sol",      color:"#077e73"},
  gemini:      {base:"qwen",     color:"#4160df", outfit:"aurora"},
} as const;

// Distinct helmet shapes and colours are drawn without replacement for one match.
export const helmets = {
  frog:"#56b767", panda:"#787f98", bee:"#f0b733", fox:"#ec7440",
  bunny:"#ed89b8", axolotl:"#b081ef", penguin:"#369acf", robot:"#29b9ae",
} as const;
export type Outfit = Extract<(typeof athletes)[keyof typeof athletes],{outfit:string}>["outfit"] | keyof typeof helmets;

function drawHelmets(replay: Replay) {
  let value = replay.seed | 0;
  for (const letter of replay.id) value = Math.imul(value ^ letter.charCodeAt(0),16777619);
  const deck = Object.keys(helmets) as (keyof typeof helmets)[];
  for (let i=deck.length-1; i>0; i--) {
    value = (Math.imul(value,1664525)+1013904223) >>> 0;
    const j = Math.floor(value / 4294967296 * (i+1));
    [deck[i],deck[j]] = [deck[j],deck[i]];
  }
  return deck;
}

export function deskPalette(replay: Replay, edition: string, solUrl: string, qwenUrl: string, twins?: {gemini:string; gemini_free:string}): Palette {
  const entries:Palette={};
  for (const [id,ch] of Object.entries(replay.characters ?? {})) {
    entries[id] = {...ch,modelUrl:"/skin/"+ch.asset};
  }
  if (edition !== "EP01-S4") return entries;
  const deck = drawHelmets(replay);
  // A season can register more coaches than the eight on screen. Only deal to
  // this match, in ID order so swapping starting seats never swaps identities.
  const ids = new Set(replay.frames[0].players.map(p=>p.bot));
  for (const id of [...ids].sort()) {
    const ch: Character | undefined = entries[id];
    if (!ch || ch.id!==id) continue;
    const style = Object.hasOwn(athletes,id) ? athletes[id as keyof typeof athletes] : undefined;
    if (ch.tag==="陪练" || (!style && (ch.tag==="免费选手" || ch.tag==="特邀嘉宾"))) {
      const helmet = deck.pop();
      if (helmet) {ch.outfit=helmet; ch.color=helmets[helmet]}
      continue;
    }
    const role = id==="gpt" || id==="gemini" ? "特邀嘉宾" : "免费选手";
    if (!style || ch.tag!==role || ch.model!==style.base) continue;
    ch.color=style.color;
    if (twins && (id==="gemini" || id==="gemini_free")) {
      ch.model=id==="gemini"?"gemini_carbon":"gemini_hydrogen";
      ch.modelUrl=twins[id];
      continue;
    }
    if ("outfit" in style) ch.outfit=style.outfit;
    if (id==="gpt") {ch.model="qwen"; ch.modelUrl=qwenUrl}
    if (id==="gpt_free") {ch.model="sol"; ch.modelUrl=solUrl}
  }
  return entries;
}
