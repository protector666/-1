import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { games as loadGames, roster } from "./data";
import { Bean, Icon } from "./Icons";
import { Loading, useLoad } from "./components/Loading";
import { Rules } from "./components/Rules";
import { Lobby } from "./pages/Lobby";
import { Watch } from "./pages/Watch";
import type { Character } from "./types";
import "./style.css";
function App() {
  const [hash, setHash] = useState(location.hash),
    [rules, setRules] = useState(false);
  useEffect(() => {
    const change = () => {
      setHash(location.hash);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const data = useLoad(async () => {
    const items = await loadGames();
    return { items, characters: await roster<Character[]>() };
  }, "catalog");
  const [, id, requested] = hash.split("/");
  const lobby = hash === "#lobby";
  const game = data.value?.items.find((g) => g.id === (id || "hex-a-gone"));
  return (
    <>
      <header>
        <div className="bar">
          <a className="brand" href="#game/hex-a-gone">
            <span className="mark">
              <Bean color="#b8fcdd" />
            </span>
            <strong>豆场</strong>
            <span className="brand-sub">AI 电子斗蛐蛐</span>
          </a>
          <nav>
            <a
              href="#game/hex-a-gone"
              aria-current={!lobby ? "page" : undefined}
            >
              <Icon name="screen" size={16} />
              观赛台
            </a>
            <a href="#lobby" aria-current={lobby ? "page" : undefined}>
              <Icon name="grid" size={15} />
              赛事大厅
            </a>
          </nav>
          <button className="guide" aria-label="规则手册" onClick={() => setRules(true)}>
            <Icon name="book" size={16} />
            <span>规则手册</span>
          </button>
        </div>
      </header>
      {data.value ? (
        lobby ? (
          <Lobby items={data.value.items} />
        ) : game ? (
          <Watch
            key={game.id}
            game={game}
            characters={data.value.characters}
            requested={requested}
          />
        ) : (
          <main className="notice">
            未找到赛场。<a href="#lobby">返回赛事大厅</a>
          </main>
        )
      ) : (
        <main>
          <Loading error={data.error} />
        </main>
      )}
      <footer>
        <span>豆场 · AI 电子斗蛐蛐</span>
        <span>赛事回放系统</span>
      </footer>
      {rules && <Rules close={() => setRules(false)} />}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
