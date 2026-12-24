import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { games as loadGames, roster } from "./data";
import { Bean, Icon } from "./Icons";
import { Loading, useLoad } from "./components/Loading";
import {episodes, genericEpisode} from "./episodes";
import { Lobby } from "./pages/Lobby";

import {ContactTrial} from "./pages/ContactTrial";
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
  const [, id, requested, archive] = hash.split("/");
  const lobby = hash === "#lobby";
  const game = data.value?.items.find((g) => g.id === (id || "hex-a-gone"));
  // The first release used match-only links; newly generated links include the season.
  const legacy = requested && !archive && game?.id==="hex-a-gone"
    ? game.seasons?.find(s=>s.version==="1.0.0") : undefined;
  const {Watch,Rules}=episodes[game?.id||""]||genericEpisode;
  const season = legacy || game?.seasons?.find(s=>s.season===(archive||game.season));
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
        ["#contact-trial","#jump-trial","#contact-v4"].includes(hash) ? <ContactTrial key={hash} kind={hash==="#jump-trial"?"jumps":hash==="#contact-v4"?"contact":"legacy"}/> : lobby ? (
          <Lobby items={data.value.items} />
        ) : game && (!archive || season) ? (
          <Watch
            key={game.id+(season?.season||"")}
            game={season?{...game,...season}:game}
            characters={data.value.characters}
            requested={requested}
          />
        ) : (
          <main className="notice">
            {game?"未找到该赛季的归档。":"未找到赛场。"}<a href="#lobby">返回赛事大厅</a>
          </main>
        )
      ) : (
        <main>
          <Loading error={data.error} />
        </main>
      )}
      <footer>
        <span>豆场 · AI 电子斗蛐蛐</span>
        <a href="./characters/CREDITS.md" target="_blank" rel="noreferrer">体素角色署名</a>
      </footer>
      {rules && <Rules version={season?.version||game?.version} close={() => setRules(false)} />}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
