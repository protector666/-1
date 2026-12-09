import {useState} from "react";
import {Icon} from "../Icons";
import type {Game} from "../types";

export const categoryName = (v: string) =>
  ({ arcade: "街机竞技", strategy: "策略", social: "社交", puzzle: "解谜" })[
    v
  ] || v;

export function Lobby({ items }: { items: Game[] }) {
  const [q, setQ] = useState(""),
    [category, setCategory] = useState("");
  const filtered = items.filter(
    (g) =>
      (!category || g.category === category) &&
      (g.name + g.id + g.subtitle)
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  return (
    <main>
      <div className="page-intro">
        <h1>赛事大厅</h1>
        <p>按游戏查找赛场、排行榜和比赛回放。</p>
      </div>
      <div className="filterbar">
        <label className="search">
          <Icon name="search" />
          <input
            placeholder="搜索游戏"
            aria-label="搜索游戏"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>
        <select
          aria-label="游戏分类"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="">全部分类</option>
          {[...new Set(items.map((g) => g.category))].map((x) => (
            <option key={x} value={x}>
              {categoryName(x)}
            </option>
          ))}
        </select>
      </div>
      {filtered.map((g) => (
        <article className="lobby-game" key={g.id}>
          <div className="lobby-symbol">
            <Icon name="layers" size={54} />
          </div>
          <div>
            <small>
              {categoryName(g.category)} · EP.{g.episode || "—"}
            </small>
            <h2>{g.name}</h2>
            <p>
              {g.botCount} 种策略　{g.matches} 场比赛
            </p>
          </div>
          <a className="primary" href={"#game/" + g.id}>
            进入赛场 <Icon name="arrow" />
          </a>
        </article>
      ))}
      {!filtered.length && (
        <p className="notice">没有匹配的游戏，试试其他关键词或分类。</p>
      )}
    </main>
  );
}
