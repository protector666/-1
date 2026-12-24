import type {Replay} from "../types";
type Item={tick:number;line:string;tag:string;seat:number;weight:number};
export function commentary(r:Replay):{feed:Item[];captions:(Item & {end:number})[]};
export function markerText(r:Replay,mark:{tick:number;tag:string}):string;
