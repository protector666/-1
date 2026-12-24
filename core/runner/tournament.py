import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
from contextlib import ExitStack
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

from core.adapters.bot_process import BotProcess
from core.registry import ROOT, discover, entrants, game_module, read_json, write_json
from core.scoring.ratings import score
from .ledger import provenance, save_inputs, snapshot_characters


def digest(paths, base):
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.relative_to(base).as_posix().encode() + b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def bot_digest(path):
    local = [p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    return digest(local+list(path.parent.glob("*.py")),path.parent)


def match(module, roster, game_id, version, seed, order, number, mode=None, *, port_factory=BotProcess):
    engine = module.Engine(seed, order, mode=mode) if mode else module.Engine(seed, order)
    ports = [port_factory(*roster[bot]) for bot in order]
    frames = [dict(**engine.frame(), events=[], actions={})]
    errors = Counter()
    decision_seats = getattr(engine,"decision_seats",None)
    try:
        while not engine.done:
            seats = decision_seats() if decision_seats else [p["seat"] for p in engine.frame()["players"] if p["alive"]]
            observed = engine.observation() if seats else None
            actions, faults = {}, {}
            for seat in seats:
                action, error = ports[seat].decide({**observed, "you":seat})
                if not module.validate(action,observed["players"][seat]):
                    action,error={"type":"STAY"},"invalid_action"
                actions[seat]=action
                if error:faults[seat]=error
            events = engine.step(actions, faults)
            errors.update(e["reason"] for e in events if e["type"] == "fault")
            frames.append(dict(**engine.frame(), events=events, actions=actions))
    finally:
        for port in ports:
            port.close()
    marks = module.highlights(frames)
    record = {"id":f"match-{number:04d}","game":game_id,"version":version,"seed":seed,
              "seats":order,"ticks":engine.tick,"standings":engine.standings(),"faults":dict(errors),
              "marks":marks,"tags":list(dict.fromkeys(m["tag"] for m in marks))}
    if "mode" in frames[0]:
        record["mode"] = frames[0]["mode"]
    if "stepHz" in frames[0]:
        record["stepHz"]=frames[0]["stepHz"]
    return record, {"schema":2 if "stepHz" in record else 1, **record, "frames":frames}


def select_roster(folder, bot_ids=None, entrants_only=False):
    available = {b["id"]:(path,b) for path,b in entrants(folder)}
    if bot_ids is not None:
        if len(set(bot_ids)) != len(bot_ids):
            raise ValueError("名单中存在重复的 Bot ID")
        missing = set(bot_ids) - available.keys()
        if missing:
            raise ValueError("未知选手 " + ", ".join(sorted(missing)))
        ids = sorted(bot_ids)
    else:
        ids = sorted(key for key,(_,b) in available.items() if not b.get("optIn"))
    if entrants_only:
        if bot_ids and any(available[key][1].get("kind") != "entrant" for key in ids):
            raise ValueError("纯参赛名单不能包含陪练")
        ids = [key for key in ids if available[key][1].get("kind") == "entrant"]
    if not ids:
        raise ValueError("没有符合条件的参赛 Bot")
    return {key:available[key] for key in ids}


def run(key, matches=60, workers=4, seed=1001, players=None, keep=10, mode=None,
        *, bot_ids=None, entrants_only=False):
    folder, info = discover()[key]
    if info["status"] != "active":
        raise ValueError("该游戏尚未启用")
    roster = select_roster(folder,bot_ids,entrants_only)
    if players is None:
        players = min(len(roster),info["maxPlayers"]) if entrants_only else info["defaultPlayers"]
    if entrants_only and players > len(roster):
        raise ValueError("纯参赛模式每名选手每局只能占一席")
    if not (1 <= matches <= 100000 and 1 <= workers <= 32 and 1 <= keep <= matches):
        raise ValueError("请检查比赛数、并发数及回放数")
    if not info["minPlayers"] <= players <= info["maxPlayers"]:
        raise ValueError("参赛人数超出游戏范围")
    ids = sorted(roster)
    module = game_module(info)
    mode = mode or info.get("defaultMode")
    if mode and mode not in info.get("modes", {}):
        raise ValueError(f"未知赛制 {mode}")
    def play(i):
        # One seed per block. Rotate the roster by one seat between matches.
        order = [ids[(i+j) % len(ids)] for j in range(players)]
        return match(module,roster,key,info["version"],seed+i//len(ids),order,i+1,mode)

    results = folder / "results"
    results.mkdir(exist_ok=True)
    with ExitStack() as cleanup:
        # Published files must inherit repository permissions, including on Windows.
        temp = results / (".run-" + uuid4().hex)
        temp.mkdir()
        cleanup.callback(shutil.rmtree, temp)
        stage = temp / "season"
        stage.mkdir()
        records, picks = [], []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for record,replay in pool.map(play,range(matches)):
                save_inputs(stage,replay)
                records.append(record)
                priority = (len(record["tags"]), sum(m["tag"] != "终局定格" for m in record["marks"]),
                            -len(record["faults"]), record["id"])
                picks.append((priority,replay))
                picks.sort(key=lambda x:x[0], reverse=True)
                del picks[keep:]
        serial = "".join(json.dumps(g,ensure_ascii=False,separators=(",",":"))+"\n" for g in records)
        (stage / "games.jsonl.gz").write_bytes(gzip.compress(serial.encode(),mtime=0))
        write_json(stage/"leaderboard.json",score(records))
        write_json(stage/"replays.json",[{"id":r["id"],"seed":r["seed"],"ticks":r["ticks"],
                   "tags":r["tags"],"winner":r["standings"][0]["bot"]} for _,r in picks])
        characters = snapshot_characters(stage,[meta for _,meta in roster.values()])
        for _,r in picks:
            r["characters"] = characters
            path=stage/"replays"/(r["id"]+".json")
            if r["schema"]>=2:
                path.parent.mkdir(exist_ok=True,parents=True)
                payload=json.dumps(r,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
                path.with_suffix(".json.gz").write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
            else:write_json(path,r)
        code_files = [p for p in folder.rglob("*") if p.is_file() and "results" not in p.relative_to(folder).parts
                      and "__pycache__" not in p.parts]
        bots = []
        for path, meta in roster.values():
            bots.append({**meta,"sha256":bot_digest(path)})
        meta = {"schema":1,"game":key,"version":info["version"],"matches":matches,"players":players,
                "baseSeed":seed,"replayCount":len(picks),"bots":bots,"python":platform.python_version(),
                **provenance(), "gameHash":digest(code_files,folder),
                "characters":characters,"inputSchema":1,"botHashSchema":2,
                "runnerHash":digest((ROOT/"core").rglob("*.py"),ROOT),
                "faults":dict(sum((Counter(g["faults"]) for g in records),Counter()))}
        if mode:
            meta["mode"] = mode
        write_json(stage/"season.json",meta)
        season = digest((p for p in stage.rglob("*") if p.is_file()),stage)[:20]
        archive = results/"seasons"/season
        archive.parent.mkdir(exist_ok=True)
        try:
            stage.rename(archive)
        except OSError:
            if not archive.is_dir():
                raise
        pointer = Path(temp)/"current.json"
        write_json(pointer,{"season":season})
        os.replace(pointer,results/"current.json")
    return archive


def current(folder):
    pointer = folder/"results"/"current.json"
    if pointer.exists():
        return folder/"results"/"seasons"/read_json(pointer)["season"]
    return None


def archives(folder):
    return sorted(p.parent for p in (folder/"results"/"seasons").glob("*/season.json"))


def catalog():
    games = []
    for folder, info in discover().values():
        season = current(folder)
        meta = read_json(season/"season.json") if season else {}
        history = []
        for path in archives(folder):
            entry = read_json(path/"season.json")
            history.append({"season":path.name, **{k:entry[k] for k in ("version","matches","replayCount","baseSeed")},
                            "mode":entry.get("mode","classic"),
                            "replayGzip":any((path/"replays").glob("*.json.gz"))})
        games.append({**info,"seasons":history,"season":season.name if season else None,"matches":meta.get("matches",0),
                      "botCount":len(meta.get("bots",entrants(folder))),"replayCount":meta.get("replayCount",0)})
    return games


def export(target):
    target = Path(target)
    for folder, info in discover().values():
        for season in archives(folder):
            shutil.copytree(season,target/info["id"]/season.name,dirs_exist_ok=True)
    write_json(target/"roster.json",read_json(ROOT/"assets"/"characters"/"roster.json"))
    write_json(target/"games.json",catalog())
