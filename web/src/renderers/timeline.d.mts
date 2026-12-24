import type {Replay} from "../types";
export const cells:number[][];
export const secondsPerTick:number;
export function tickDuration(replay:Replay):number;
export function wideCamera(drum:boolean,focus?:number):{target:number[];width:number};
export const modelNames:Record<string,string>;
export interface Pose {seat:number;bot:string;x:number;y:number;z:number;tilt:number;yaw:number;roll?:number;feet?:number[][];support?:number[];pitch:number;squash:number;leg:number;arm:number;visible:boolean;falling:boolean;source:number;layer:number;landing:number[]|null;shadow:number[];shadowVisible?:boolean;air:number}
export interface Pose {hip?:number}
export interface Tile {id:number;layer:number;x:number;y:number;z:number;tilt:number;scale:number;state:number;opacity:number;ice:boolean}
export function sample(replay:Replay,time:number,shot?:number[]|null,eye?:number[]):{time:number;drum:boolean;actors:Pose[];tiles:Tile[];camera:{target:number[],width:number}};
export function soundsBetween(replay:Replay,start:number,end:number):{time:number;sound:string}[];
