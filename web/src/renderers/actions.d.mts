import type {Replay} from "../types";
export function actionsThrough(replay:Replay,tick:number):Record<"jump"|"dive"|"collision"|"grab"|"recover",number>[];
