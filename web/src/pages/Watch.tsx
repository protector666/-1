import {useMemo,useState} from "react";
import {actionsThrough} from "../renderers/actions.mjs";
import {commentary} from "../renderers/commentary.mjs";
import {assetUrl,file} from "../data";
import {Icon,Bean} from "../Icons";
import {Stage} from "../Stage";
import {FlatReplay} from "../components/FlatReplay";
import {renderers} from "../renderers";
import {Loading,useLoad} from "../components/Loading";
import {categoryName} from "./Lobby";
import {layerNames,matchNo} from "../types";
import type {Game,Character,Season,Standing,Pick,Palette,Replay} from "../types";

function Thumbnail({
  game,
  item,
  palette,
}: {
  game: Game;
  item: Pick;
  palette: Palette;
}) {
  const { value } = useLoad(
    () => file<Replay>(game, "replays/" + item.id + ".json"),
    game.season + item.id,
  );
  return (
    <div className="thumbnail">
      {value && renderers[game.id] && (
        <FlatReplay replay={value} time={value.ticks*.43} focus={-1} palette={palette} auto={false}/>
      )}
      <span>
        <Icon name="play" size={12} /> {item.ticks} T
      </span>
    </div>
  );
}
export function Watch({
  game,
  characters,
  requested,
}: {
  game: Game;
  characters: Character[];
  requested?: string;
}) {
  const meta = useLoad(
    () =>
      Promise.all([
        file<Season>(game, "season.json"),
        file<Standing[]>(game, "leaderboard.json"),
        file<Pick[]>(game, "replays.json"),
      ]),
    game.id + game.season,
  );
  const palette=useMemo(()=>{
    const entries:Palette={};
    meta.value?.[0].bots.forEach((bot,i)=>{
      const snapshot=meta.value?.[0].characters;
      const ch=snapshot?snapshot[bot.id]:characters.find(c=>c.id===(bot.character||bot.id));
      entries[bot.id]={
        id:ch?.id||bot.id,name:bot.name,
        modelUrl:ch?.asset?assetUrl(game,ch.asset):undefined,
        color:ch?.color||["#f7a9b6","#7cdaca","#ffd08e","#ac9eea"][i%4],
        tag:snapshot?ch?.tag||bot.model||"参赛策略":bot.model||"历史策略",
      };
    });
    return entries;
  },[meta.value,characters,game]);
  if (!game.season)
    return (
      <main>
        <h1>{game.name}</h1>
        <p className="notice">暂无赛事成绩。</p>
      </main>
    );
  if (!meta.value)
    return (
      <main>
        <Loading error={meta.error} />
      </main>
    );
  const [season, board, picks] = meta.value;
  return (
    <Show
      game={game}
      palette={palette}
      picks={picks}
      board={board}
      season={season}
      selected={requested || picks[0]?.id}
    />
  );
}
function Show({
  game,
  palette,
  picks,
  board,
  season,
  selected,
}: {
  game: Game;
  palette: Palette;
  picks: Pick[];
  board: Standing[];
  season: Season;
  selected: string;
}) {
  const [tick, setTick] = useState(0),
    [tab, setTab] = useState("rank"),
    [filter, setFilter] = useState(""),
    [page, setPage] = useState(0);
  const filtered = picks.filter((p) => !filter || p.tags.includes(filter));
  const visible = filtered.slice(page * 4, page * 4 + 4);
  const found = picks.some((p) => p.id === selected);
  const loaded = useLoad(
    () =>
      found
        ? file<Replay>(game, "replays/" + selected + ".json")
        : Promise.reject(),
    game.season + selected,
  );
  const replay = loaded.value,
    frame = replay?.frames[Math.min(tick, replay.ticks)],
    base = season.bots.every((b) => b.kind === "baseline");
  const bulletin=replay?commentary(replay).feed:[];
  const counts=tab==="actions" && replay?.stepHz?actionsThrough(replay,tick):null;
  const recent=bulletin.filter(item=>item.tick<=tick).slice(-2).reverse();
  const inputLabels:Record<string,string>={MOVE:"移动",JUMP:"起跳",DIVE:"飞扑",GRAB:"抓取",STAY:"制动"};
  const seatInput=new Map<number,string>();
  if(tab==="seats"&&replay?.stepHz){
    for(const f of replay.frames.slice(Math.max(0,tick-12),tick+1)){
      for(const [seat,a] of Object.entries(f.actions)){
        if(a?.type)seatInput.set(+seat,((f.tick-1)/replay.stepHz).toFixed(2)+" 秒 · "+inputLabels[a.type]);
      }
    }
  }
  return (
    <main>
      <div className="eyeline">
        <span className="ep">EP. {game.episode || "—"}</span>
        <span>{categoryName(game.category)}</span>
        <i /> <span>{base ? "陪练赛" : "策略对抗赛"}</span>
      </div>
      <div className="title-row">
        <div>
          <h1>{game.name}</h1>
          <p className="subtitle">
            {game.subtitle} <b>/</b> {game.modes?.[replay?.mode||"classic"]||"三层六角生存赛"}
          </p>
        </div>
        <div className="summary">
          <div>
            <strong>{String(season.players).padStart(2, "0")}</strong>
            <small>参赛席位</small>
          </div>
          <div>
            <strong>{game.matches}</strong>
            <small>已赛场次</small>
          </div>
          <div>
            <strong>{game.replayCount}</strong>
            <small>精选回放</small>
          </div>
        </div>
      </div>
      <div className="season-bar">
        <label>赛季与玩法 <select aria-label="赛季与玩法" value={game.season||""} onChange={e=>{location.hash="#game/"+game.id+"//"+e.target.value;}}>
          {game.seasons?.map(s=><option value={s.season} key={s.season}>{game.modes?.[s.mode]||s.mode} · v{s.version} · {s.matches} 场 · {s.baseSeed} / {s.season.slice(0,4)}</option>)}
        </select></label>
        <div className="film-links"><a href="./films/v6-duel.html" target="_blank" rel="noreferrer">v6 双屏对照</a><a href="./films/v6-roller-002.mp4" target="_blank" rel="noreferrer">v6 滚筒决胜</a><a href="./films/v5-tactics-roller-003.mp4" target="_blank" rel="noreferrer">新陪练滚筒全场</a><a href="./films/v5-compare.mp4" target="_blank" rel="noreferrer">v4 / v5 实赛对照</a><a href="./films/v5-roller-003.mp4" target="_blank" rel="noreferrer">v5 原陪练对照场</a><a href="#jump-trial">三种起跳侧面回放</a><a href="#contact-v4">三人侧撞救步</a>
        <a href="./films/v4-roller-003.mp4" target="_blank" rel="noreferrer">v4 滚筒全场</a>
        <a href="./films/v4-bridge-004-brake.mp4" target="_blank" rel="noreferrer">07 号急停折返</a>
        <a href="#contact-trial">v3 同砖对照</a><a href="./films/physics-bridge.mp4" target="_blank" rel="noreferrer">v3 窄桥全场</a><a href="./films/bridge-050.mp4" target="_blank" rel="noreferrer"><Icon name="film" size={15}/> v2 窄桥 050</a>
        <a href="./films/ep01-057.mp4" target="_blank" rel="noreferrer"><Icon name="film" size={15}/> 初届 057 短片</a></div>
      </div>
      <div className="watch-grid">
        <section className="panel stage-panel">
          {replay && renderers[game.id] ? (
            <Stage
              key={selected}
              replay={replay}
              palette={palette}
              onFrame={setTick}
            />
          ) : replay ? (
            <p className="notice">此游戏尚未注册回放渲染器。</p>
          ) : (
            <Loading error={loaded.error} />
          )}
        </section>
        <aside className="panel side">
          <div className="section-title">
            <i className="tile-icon amber">
              <Icon name="trophy" />
            </i>
            <h2>赛事数据</h2>
          </div>
          <div className="tabs" role="group" aria-label="赛事数据">
            <button
              aria-pressed={tab === "rank"}
              onClick={() => setTab("rank")}
            >
              积分榜
            </button>
            <button
              aria-pressed={tab === "seats"}
              onClick={() => setTab("seats")}
            >
              本局选手
            </button>
            {replay?.stepHz && <button aria-pressed={tab==="actions"} onClick={()=>setTab("actions")}>战术统计</button>}
          </div>
          {counts && frame ? (
            <div className="action-panel">
              <p>截至 {(tick/(replay?.stepHz||60)).toFixed(2)} 秒 · 场上实际动作</p>
              <table aria-label="逐席战术统计">
                <thead><tr><th>席位</th><th>跳</th><th>扑</th><th>撞</th><th>抓</th><th>救稳</th></tr></thead>
                <tbody>{frame.players.map(p=>{
                  const row=counts[p.seat];
                  return <tr key={p.seat} className={p.alive?"":"eliminated"}>
                    <th scope="row"><i style={{background:palette[p.bot].color}}/>{String(p.seat+1).padStart(2,"0")} {palette[p.bot].name}</th>
                    <td>{row.jump}</td><td>{row.dive}</td><td>{row.collision}</td><td>{row.grab}</td><td>{row.recover}</td></tr>;
                })}</tbody>
              </table>
              <p>碰撞双方各记一次。抓取与救步只计成功。</p>
            </div>
          ) : tab === "rank" ? (
            <>
              <div className="rank-head">
                <span>策略 / 排名</span>
                <span>Elo 积分</span>
              </div>
              <div className="rank-list">
                {board.map((s, i) => (
                  <div className="rank-row" key={s.bot}>
                    <b className={"place p" + i}>
                      {String(i + 1).padStart(2, "0")}
                    </b>
                    <span
                      className="avatar"
                      style={{ background: palette[s.bot].color + "32" }}
                    >
                      <Bean color={palette[s.bot].color} />
                    </span>
                    <div className="person">
                      <strong>{palette[s.bot].name}{!base && season.bots.find(b=>b.id===s.bot)?.kind==="baseline"?" · 陪练":""}</strong>
                      <small>{palette[s.bot].tag}</small>
                    </div>
                    <div className="score">
                      <strong>{s.elo.toFixed(0)}</strong>
                      <small>胜率 {(s.winRate * 100).toFixed(1)}%</small>
                    </div>
                  </div>
                ))}
              </div>
              <details>
                <summary>完整排名统计</summary>
                <table>
                  <thead>
                    <tr>
                      <th>选手</th>
                      <th>夺冠</th>
                      <th>席次</th>
                      <th>平均名次</th>
                    </tr>
                  </thead>
                  <tbody>
                    {board.map((s) => (
                      <tr key={s.bot}>
                        <td>{palette[s.bot].name}</td>
                        <td>{s.wins}</td>
                        <td>{s.entries}</td>
                        <td>{s.avgRank}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            </>
          ) : (
            <div className="seat-list">
              {frame?.players.map((p) => (
                <div key={p.seat} className={p.alive ? "" : "out"}>
                  <b>{String(p.seat + 1).padStart(2, "0")}</b>
                  <i style={{ background: palette[p.bot].color }} />
                  <div className="person"><strong>{palette[p.bot].name}</strong>
                  {seatInput.has(p.seat)&&<small>输入于 {seatInput.get(p.seat)}</small>}</div>
                  <span>{p.alive ? (p.grounded===false?"腾空":replay?.mode==="roller"?"筒面":layerNames[p.layer]) : "已淘汰"}</span>
                </div>
              ))}
            </div>
          )}
          <div className="feed">
            <h3>
              <Icon name="pulse" size={16} /> 场内快讯
            </h3>
            {recent.length ? (
              recent.map(({ tick: t, line }, i) => (
                <p key={i}>
                  <b>T{t}</b>
                  {line}
                </p>
              ))
            ) : (
              <p>
                <b>T000</b>
                {season.players} 名选手已在{replay?.mode==="roller"?"滚筒":"顶层"}就位
              </p>
            )}
          </div>
        </aside>
      </div>
      <section className="library">
        <div className="library-head">
          <div className="section-title">
            <i className="tile-icon">
              <Icon name="film" />
            </i>
            <h2>回放片库</h2>
            <span className="count">{picks.length}</span>
          </div>
          <select
            aria-label="高光筛选"
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setPage(0);
            }}
          >
            <option value="">全部高光</option>
            {[...new Set(picks.flatMap((p) => p.tags))].map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
          <button
            className="tool"
            aria-label="上一组回放"
            disabled={!page}
            onClick={() => setPage(page - 1)}
          >
            <Icon name="left" size={15} />
          </button>
          <button
            className="tool"
            aria-label="下一组回放"
            disabled={(page + 1) * 4 >= filtered.length}
            onClick={() => setPage(page + 1)}
          >
            <Icon name="right" size={15} />
          </button>
        </div>
        <div className="cards">
          {visible.map((p) => (
            <a
              key={p.id}
              aria-current={selected === p.id ? "true" : undefined}
              href={"#game/" + game.id + "/" + p.id + "/" + game.season}
              onClick={() => {
                window.scrollTo({ top: 0, behavior: "instant" });
              }}
            >
              <Thumbnail game={game} item={p} palette={palette} />
              <div className="card-info">
                <strong>第 {matchNo(p.id)} 场</strong>
                <small>{p.tags.slice(0, 2).join(" · ")}</small>
              </div>
            </a>
          ))}
        </div>
      </section>
    </main>
  );
}
