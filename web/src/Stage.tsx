import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Frame, Palette, Replay } from "./types";
import { layerColors, layerNames, matchNo } from "./types";
import { renderers } from "./renderers";
import { Icon } from "./Icons";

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
  const tick = Math.min(Math.ceil(pos), replay.ticks),
    frame = replay.frames[tick],
    alive = frame.players.filter((p) => p.alive).length;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const progress = reduced || Number.isInteger(pos) ? 1 : pos - Math.floor(pos);
  useEffect(() => onFrame(tick), [onFrame, tick]);
  function toggle() {
    if (!play && pos >= replay.ticks) setPos(0);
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
      const delta = (Math.min(now - then, 150) / 340) * speed;
      then = now;
      setPos((p) => Math.min(p + delta, replay.ticks));
      id = requestAnimationFrame(advance);
    }
    id = requestAnimationFrame(advance);
    return () => cancelAnimationFrame(id);
  }, [play, speed, replay]);
  useEffect(() => {
    if (pos >= replay.ticks) setPlay(false);
  }, [pos, replay]);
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
        <label className="view-label">
          <Icon name="layers" size={15} />
          <select
            aria-label="舞台视角"
            value={layer}
            onChange={(e) => setLayer(+e.target.value)}
          >
            <option value={-1}>全景视角</option>
            {[2, 1, 0].map((z) => (
              <option key={z} value={z}>
                {layerNames[z]}视角
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="screen-wrap">
        <Board
          game={replay.game}
          frame={frame}
          prev={replay.frames[Math.max(0, tick - 1)]}
          progress={progress}
          layer={layer}
          palette={palette}
        />
        <div className="broadcast">
          <b /> 比赛回放
        </div>
        <div className="alive-hud">
          <small>存活</small>
          <strong>{String(alive).padStart(2, "0")}</strong>
          <span>/ {String(frame.players.length).padStart(2, "0")}</span>
        </div>
        <div className="stage-caption">
          <span className="cross">⌖</span>{" "}
          {layer < 0 ? "全景" : layerNames[layer]}机位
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
            value={tick}
            onChange={(e) => seek(+e.target.value)}
            style={
              {
                "--progress": (tick / replay.ticks) * 100 + "%",
              } as React.CSSProperties
            }
          />
          <div className="marks">
            {replay.marks.map((m, i) => (
              <button
                key={i}
                style={{ left: (m.tick / replay.ticks) * 100 + "%" }}
                onClick={() => seek(m.tick)}
                title={m.tag + " · Tick " + m.tick}
                aria-label={m.tag + " " + m.tick}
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
            disabled={tick === 0}
            onClick={() => seek(tick - 1)}
          >
            <Icon name="prev" size={16} />
          </button>
          <button
            className="tool"
            aria-label="下一帧"
            disabled={tick === replay.ticks}
            onClick={() => seek(tick + 1)}
          >
            <Icon name="next" size={16} />
          </button>
          <span className="tick-count">
            {String(tick).padStart(3, "0")}{" "}
            <em>/ {String(replay.ticks).padStart(3, "0")}</em>
          </span>
          <div className="spacer" />
          <select
            className="speed"
            value={speed}
            aria-label="播放速度"
            onChange={(e) => setSpeed(+e.target.value)}
          >
            {[0.5, 1, 2, 4].map((s) => (
              <option key={s} value={s}>
                {s}×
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
        {[2, 1, 0].map((z) => (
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
            {layerNames[z]}
          </button>
        ))}
      </div>
    </div>
  );
}
