import {Watch} from "./pages/Watch";
import {Rules} from "./components/Rules";
import {Loading,useLoad} from "./components/Loading";
import {file} from "./data";
import type {Game,Pick,Season,Standing} from "./types";

// A game can register a completely different renderer, transport and rules dialog.
export const episodes:Record<string,{Watch:typeof Watch;Rules:typeof Rules}>={
  "hex-a-gone":{Watch,Rules}
};

function Results({game}: {game:Game}){
  const meta=useLoad(()=>Promise.all([file<Season>(game,"season.json"),
    file<Standing[]>(game,"leaderboard.json"),file<Pick[]>(game,"replays.json")]),game.id+game.season);
  if(!meta.value)return <Loading error={meta.error}/>;
  const [season,board,picks]=meta.value;
  const names=new Map(season.bots.map(b=>[b.id,b.name+(b.kind==="baseline"?"（陪练）":"")]));
  return <>
    <div className="season-bar"><label>赛季 <select value={game.season||""}
      onChange={e=>{location.hash="#game/"+game.id+"//"+e.target.value;}}>
      {game.seasons?.map(s=><option key={s.season} value={s.season}>v{s.version} · {s.matches} 场 · {s.season.slice(0,6)}</option>)}
    </select></label></div>
    <h2>赛季排名</h2>
    <ol>{board.map(b=><li key={b.bot}>{names.get(b.bot)} · {b.wins} 胜 / {b.entries} 席次 · Elo {b.elo}</li>)}</ol>
    <h2>精选赛果</h2>
    {picks.map(p=><p key={p.id}>{p.id}　冠军 {names.get(p.winner)}</p>)}
  </>;
}

export const genericEpisode:typeof episodes[string]={
  Watch:({game})=><main><h1>{game.name}</h1>
    {game.season?<Results game={game}/>:<p className="notice">暂无赛事成绩。</p>}</main>,
  Rules:({close,version})=><dialog open><h2>比赛规则 · {version}</h2>
    <p>该游戏的比赛规则见随附的 RULES.md。</p><button onClick={close}>关闭</button></dialog>
};
