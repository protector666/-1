import type { Game } from "./types";
let live = false;
async function get<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw Error("无法读取赛事数据");
  return res.json() as Promise<T>;
}
export async function games(): Promise<Game[]> {
  if (!["localhost", "127.0.0.1", "[::1]"].includes(location.hostname))
    return get<Game[]>("./data/games.json");
  try {
    const list = await get<Game[]>("/api/games");
    if (!Array.isArray(list)) throw Error();
    live = true;
    return list;
  } catch {
    live = false;
    return get<Game[]>("./data/games.json");
  }
}
export function roster<T>() {
  return get<T>(live ? "/api/roster" : "./data/roster.json");
}
export function assetUrl(game: Game, asset:string) {
  if(!/^[a-f0-9]{64}\.glb$/.test(asset)) throw Error("无效的赛季模型编号");
  return (live?"/api/games/":"./data/")+game.id+"/"+game.season+"/models/"+asset;
}
export function file<T>(game: Game, path: string) {
  if(!live && game.replayGzip && path.startsWith("replays/")){
    return fetch("./data/"+game.id+"/"+game.season+"/"+path+".gz").then(async response=>{
      if(!response.ok)throw Error("读取物理回放失败");
      const body=await response.blob();
      const prefix=new Uint8Array(await body.slice(0,2).arrayBuffer());
      if(prefix[0]===31 && prefix[1]===139)return new Response(body.stream().pipeThrough(new DecompressionStream("gzip"))).json() as Promise<T>;
      return JSON.parse(await body.text()) as T;
    });
  }
  return get<T>(
    (live ? "/api/games/" : "./data/") +
      game.id +
      "/" +
      game.season +
      "/" +
      path,
  );
}
