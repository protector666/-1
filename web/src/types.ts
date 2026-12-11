export type Game = {
  id: string;
  name: string;
  subtitle?: string;
  episode?: string;
  category: string;
  version: string;
  status: string;
  season: string | null;
  matches: number;
  botCount: number;
  replayCount: number;
  defaultPlayers: number;
  modes?: Record<string,string>;
  seasons?: {season:string;version:string;mode:string;matches:number;replayCount:number;baseSeed:number}[];
};
export type Character = {
  id: string;
  name: string;
  color: string;
  tag: string;
  number?: string;
};
export type Bot = {
  id: string;
  name: string;
  kind?: string;
  character?: string;
  model?: string;
};
export type Season = { bots: Bot[]; players: number; baseSeed: number };
export type Standing = {
  bot: string;
  elo: number;
  avgRank: number;
  wins: number;
  entries: number;
  winRate: number;
};
export type Pick = {
  id: string;
  seed: number;
  ticks: number;
  tags: string[];
  winner: string;
};
export type Player = {
  seat: number;
  bot: string;
  q: number;
  r: number;
  layer: number;
  alive: boolean;
  cd: number;
  out: number | null;
  reason: string | null;
};
export type Event = {
  type: string;
  seat?: number;
  seats?: number[];
  from?: number;
  to?: number;
  reason?: string;
  gap?: boolean;
};
export type Frame = {
  mode?:string;
  tick: number;
  tiles: string[];
  players: Player[];
  events: Event[];
  actions: Record<string, { type?: string } | null>;
};
export type Replay = Pick & {
  mode?:string;
  version:string;
  game: string;
  frames: Frame[];
  marks: { tick: number; tag: string }[];
  standings: { rank: number; seat: number; bot: string }[];
};
export type Palette = Record<string, Character>;
export const layerNames = ["底层", "中层", "顶层"];
export const layerColors = ["#ff739c", "#ffbb5b", "#48dacf"];
export const matchNo = (id: string) =>
  id
    .split("-")
    .pop()!
    .replace(/^0+(?=\d{3})/, "");
