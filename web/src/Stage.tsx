import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Frame, Palette, Replay } from "./types";
import { layerColors, layerNames, matchNo } from "./types";
import { renderers } from "./renderers";
import { Icon } from "./Icons";
import {MatchScene} from "./components/MatchScene";
import {commentary,markerText} from "./renderers/commentary.mjs";
import {soundsBetween,tickDuration} from "./renderers/timeline.mjs";
const cueNotes:Record<string,number[]>={step:[145,76,.07],land:[185,65,.10],jump:[360,790,.16],fall:[510,90,.36],grab:[180,270,.12],crack:[600,120,.09]};

export function Board({
  game,
  frame,
  prev = frame,
  progress = 1,
  layer = -1,
  palette,
  mini = false,
}: {
  game: string;
  frame: Frame;
  prev?: Frame;
  progress?: number;
  layer?: number;
  palette: Palette;
  mini?: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d");
    if (!c) return;
    c.setTransform(mini ? 0.2 : 1, 0, 0, mini ? 0.2 : 1, 0, 0);
    renderers[game]?.(c, frame, prev, progress, layer, palette, mini);
  }, [game, frame, prev, progress, layer, palette, mini]);
  return (
    <canvas
      ref={ref}
      width={mini ? 192 : 960}
      height={mini ? 108 : 540}
      aria-label={layer < 0 ? "三层比赛舞台" : layerNames[layer] + "砖块地图"}
    />
  );
}

export function Stage({
  replay,
  palette,
  onFrame,
}: {
  replay: Replay;
  palette: Palette;
  onFrame: (tick: number) => void;
}) {
  const [pos, setPos] = useState(0),
    [play, setPlay] = useState(false),
    [speed, setSpeed] = useState(1);
  const [layer, setLayer] = useState(-1),
    [clean, setClean] = useState(false);
  const [showExit, setShowExit] = useState(false);
  const [camera,setCamera]=useState(()=>window.matchMedia("(prefers-reduced-motion: reduce)").matches?"wide":"director");
  const [sound,setSound]=useState(false);
  const secondsPerTick=tickDuration(replay),displayFps=replay.stepHz||30;
  const [fallback,setFallback]=useState(false);
  const audio=useRef<AudioContext|null>(null);
  const tick = Math.min(Math.floor(pos), replay.ticks),
    frame = replay.frames[tick],
    alive = frame.players.filter((p) => p.alive).length;
  const caption=commentary(replay).captions.find(c=>tick>=c.tick && tick<c.end);
  const layers=replay.mode==="roller"?[0]:[2,1,0];
  const layerName=(z:number)=>replay.mode==="roller"?"筒面":layerNames[z];
  const sounded=useRef(0);
  useEffect(()=>{
    const start=sounded.current;sounded.current=pos;
    if(!play || !sound || !audio.current || pos<=start)return;
    const ctx=audio.current;
    for(const {sound:cue} of soundsBetween(replay,start,pos)){
      const [from,to,len]=cueNotes[cue];
      const wave=ctx.createOscillator(),gain=ctx.createGain(),now=ctx.currentTime;
      wave.type=cue==="crack"?"triangle":"sine";wave.frequency.setValueAtTime(from,now);wave.frequency.exponentialRampToValueAtTime(to,now+len);
      gain.gain.setValueAtTime(.001,now);gain.gain.exponentialRampToValueAtTime(.08,now+.005);gain.gain.exponentialRampToValueAtTime(.001,now+len);
      wave.connect(gain);gain.connect(ctx.destination);wave.start(now);wave.stop(now+len);
    }
  },[pos,replay,play,sound]);
  useEffect(()=>()=>{if(audio.current)void audio.current.close()},[]);
  useEffect(() => onFrame(tick), [onFrame, tick]);
  function toggle() {
    if (!play && speed>0 && pos >= replay.ticks) setPos(0);
    if (!play && speed<0 && pos<=0) setPos(replay.ticks);
    setPlay((v) => !v);
  }
  function seek(n: number) {
    setPlay(false);
    setPos(Math.max(0, Math.min(n, replay.ticks)));
  }
  useEffect(() => {
    if (!play) return;
    let id = 0,
      then = performance.now();
    function advance(now: number) {
      const delta = (Math.min(now - then, 150) / (secondsPerTick*1000)) * speed;
      then = now;
      setPos((p) => Math.max(0,Math.min(p + delta, replay.ticks)));
      id = requestAnimationFrame(advance);
    }
    id = requestAnimationFrame(advance);
    return () => cancelAnimationFrame(id);
  }, [play, speed, replay]);
  useEffect(() => {
    if ((speed>0&&pos>=replay.ticks)||(speed<0&&pos<=0)) setPlay(false);
  }, [pos, replay,speed]);
  useEffect(() => {
    if (!clean) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    let hideTimer = 0;
    function revealExit() {
      setShowExit(true);
      clearTimeout(hideTimer);
      hideTimer = window.setTimeout(() => setShowExit(false), 1500);
    }
    revealExit();
    window.addEventListener("pointermove", revealExit);
    window.addEventListener("pointerdown", revealExit);
    function keys(event: KeyboardEvent) {
      if (event.key === "Escape") setClean(false);
      if (event.code === "Space" && event.target === document.body) {
        event.preventDefault();
        setPlay((p) => !p);
      }
    }
    window.addEventListener("keydown", keys);
    return () => {
      document.body.style.overflow = previous;
      clearTimeout(hideTimer);
      window.removeEventListener("pointermove", revealExit);
      window.removeEventListener("pointerdown", revealExit);
      window.removeEventListener("keydown", keys);
    };
  }, [clean]);
  return (
    <div className={"stage " + (clean ? "clean" : "")}>
      <div className="stage-heading">
        <div className="section-title">
          <i className="tile-icon">
            <Icon name="screen" />
          </i>
          <h2>主舞台</h2>
          <span className="divider" />{" "}
          <span className="match-id">第 {matchNo(replay.id)} 场</span>
        </div>
        <div className="camera-tools"><select aria-label="镜头模式" value={fallback&&camera==="free"?"wide":camera} onChange={e=>setCamera(e.target.value)}>
          <option value="director">导播跟拍</option><option value="wide">固定机位</option><option value="free" disabled={fallback}>自由环绕</option>
        </select><label className="view-label">
          <Icon name="layers" size={15} />
          <select
            aria-label="舞台视角"
            value={layer}
            onChange={(e) => setLayer(+e.target.value)}
          >
            <option value={-1}>全景视角</option>
            {layers.map((z) => (
              <option key={z} value={z}>
                {layerName(z)}视角
              </option>
            ))}
          </select>
        </label></div>
      </div>
      <div className="screen-wrap">
        <MatchScene replay={replay} palette={palette} time={pos} layer={layer} camera={camera} onFallback={setFallback}/>
        <div className="broadcast">
          <b /> 比赛回放
        </div>
        <div className="alive-hud">
          <small>存活</small>
          <strong>{String(alive).padStart(2, "0")}</strong>
          <span>/ {String(frame.players.length).padStart(2, "0")}</span>
        </div>
        {caption && <div className="referee-line">{caption.line}</div>}
        <div className="stage-caption">
          <span className="cross">⌖</span>{" "}
          {camera==="free"&&!fallback?"拖动旋转 · 滚轮缩放":layer < 0 ? "全景机位" : layerName(layer)+"机位"}
          {frame.iceStep && replay.mode==="ice" ? " · 中层余冰 "+frame.tiles[1].replaceAll("0","").length+" 块" : ""}
          {frame.drumSpeed && replay.mode==="roller" ? " · 筒面余砖 "+frame.tiles[0].replaceAll("0","").length+" 块" : ""}
        </div>
        <div className="tick-hud">TICK {String(tick).padStart(3, "0")}</div>
        {pos === replay.ticks && <div className="winner-hud" role="status">
          <Icon name="trophy" size={18}/>
          <span>本场冠军</span>
          <strong>{palette[replay.standings[0].bot]?.name} · {replay.standings[0].seat+1} 号</strong>
        </div>}
        {clean && (
          <button className="exit-clean" data-shown={showExit} onClick={() => setClean(false)}>
            退出录屏视图 · Esc
          </button>
        )}
      </div>
      <div className="transport">
        <div className="scrubber">
          <input
            aria-label="回放进度"
            type="range"
            min="0"
            max={replay.ticks}
            step="any"
            value={pos}
            onChange={(e) => seek(+e.target.value)}
            style={
              {
                "--progress": (pos / replay.ticks) * 100 + "%",
              } as React.CSSProperties
            }
          />
          <div className="marks">
            {replay.marks.map((m, i) => (
              <button
                key={i}
                style={{ left: (m.tick / replay.ticks) * 100 + "%" }}
                onClick={() => seek(m.tick)}
                title={markerText(replay,m) + " · Tick " + m.tick}
                aria-label={markerText(replay,m) + " " + m.tick}
              />
            ))}
          </div>
        </div>
        <div className="transport-line">
          <button
            className="play"
            aria-label={play ? "暂停" : "播放"}
            onClick={toggle}
          >
            <Icon name={play ? "pause" : "play"} size={17} />
          </button>
          <button
            className="tool"
            aria-label="上一帧"
            title="上一画面帧，Shift 点击回到上一回合"
            disabled={pos === 0}
            onClick={e => seek(e.shiftKey?Math.ceil(pos)-1:pos-1/(displayFps*secondsPerTick))}
          >
            <Icon name="prev" size={16} />
          </button>
          <button
            className="tool"
            aria-label="下一帧"
            disabled={tick === replay.ticks}
            title="下一画面帧，Shift 点击进入下一回合"
            onClick={e => seek(e.shiftKey?tick+1:pos+1/(displayFps*secondsPerTick))}
          >
            <Icon name="next" size={16} />
          </button>
          <span className="tick-count">
            {String(tick).padStart(3, "0")}{" "}
            <em>/ {String(replay.ticks).padStart(3, "0")}</em>
          </span>
          <div className="spacer" />
          <button className="audio-btn" aria-label="比赛音效" aria-pressed={sound} onClick={()=>{
            if(!sound){audio.current??=new AudioContext();void audio.current.resume();}
            setSound(!sound);
          }}>{sound?"音效开":"音效关"}</button>
          <select
            className="speed"
            value={speed}
            aria-label="播放速度"
            onChange={(e) => setSpeed(+e.target.value)}
          >
            {[-1,0.5, 1, 2, 4].map((s) => (
              <option key={s} value={s}>
                {s<0?"倒放":s+"×"}
              </option>
            ))}
          </select>
          <button className="record" onClick={() => setClean(true)}>
            <Icon name="expand" size={15} />
            <span>录屏视图</span>
          </button>
        </div>
      </div>
      <div className="layer-strip">
        <span>
          <Icon name="layers" size={15} /> 分层监视
        </span>
        {layers.map((z) => (
          <button
            key={z}
            aria-pressed={layer === z}
            onClick={() => setLayer(layer === z ? -1 : z)}
          >
            <Board
              game={replay.game}
              frame={frame}
              palette={palette}
              layer={z}
              mini
            />
            <i style={{ background: layerColors[z] }} />
            {layerName(z)}
          </button>
        ))}
      </div>
    </div>
  );
}
