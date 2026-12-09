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
export function file<T>(game: Game, path: string) {
  return get<T>(
    (live ? "/api/games/" : "./data/") +
      game.id +
      "/" +
      game.season +
      "/" +
      path,
  );
}
