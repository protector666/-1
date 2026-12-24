"""Compact per-decision logs. Playback invokes the versioned referee, never a Bot."""
import gzip
import hashlib
from importlib.metadata import version
import json
import os
import platform
import subprocess

from core.registry import ROOT, SLUG, discover, game_module, read_json


def save_inputs(stage, replay):
    target = stage / "inputs" / (replay["id"]+".json.gz")
    target.parent.mkdir(exist_ok=True)
    steps = []
    for frame in replay["frames"][1:]:
        faults = {e["seat"]:e["reason"] for e in frame["events"] if e["type"]=="fault"}
        if frame["actions"] or faults:
            steps.append([frame["tick"], frame["actions"], faults])
    payload = json.dumps({"schema":1,"steps":steps},separators=(",",":")).encode()
    target.write_bytes(gzip.compress(payload,mtime=0))


def reconstruct(season, match_id):
    meta = read_json(season/"season.json")
    with gzip.open(season/"games.jsonl.gz","rt",encoding="utf8") as stream:
        record = next((r for r in map(json.loads,stream) if r["id"]==match_id),None)
    if not record:
        raise ValueError("比赛不存在")
    source = season/"inputs"/(match_id+".json.gz")
    if not source.is_file():
        raise ValueError("该历史赛季没有逐局输入日志")
    data = read_json(source)
    if data.get("schema") != 1:
        raise ValueError("输入日志版本不受支持")
    game = game_module(discover()[meta["game"]][1])
    replay = getattr(game,"replay_engine",None)
    if replay is None:
        raise ValueError("游戏尚未注册历史裁判")
    engine = replay(record)
    steps = {tick:(actions,faults) for tick,actions,faults in data["steps"]}
    if len(steps)!=len(data["steps"]) or any(t<1 or t>record["ticks"] for t in steps):
        raise ValueError("输入日志帧号无效")
    frames = [dict(**engine.frame(),events=[],actions={})]
    for t in range(1,record["ticks"]+1):
        actions,errors = steps.get(t,({},{}))
        actions = {int(k):v for k,v in actions.items()}
        errors = {int(k):v for k,v in errors.items()}
        if hasattr(engine,"decision_seats") and set(actions)!=set(engine.decision_seats()):
            raise ValueError(f"第 {t} 帧席位不符")
        events = engine.step(actions, errors)
        frames.append(dict(**engine.frame(),events=events,actions=actions))
    actual_faults = {}
    for f in frames:
        for e in f["events"]:
            if e["type"]=="fault":
                actual_faults[e["reason"]] = actual_faults.get(e["reason"],0)+1
    if actual_faults!=record["faults"]:
        raise ValueError("故障日志与原赛果不一致")
    if not engine.done or engine.standings()!=record["standings"]:
        raise ValueError("复算结果不同，请核对来源及运行环境")
    return {**record,"frames":frames,"schema":2 if "stepHz" in record else 1,
            "characters":meta.get("characters",{})}


def provenance():
    commit = os.environ.get("GITHUB_SHA")
    base, dirty = commit, None
    if not commit:
        def git(*args):
            return subprocess.check_output(["git","--no-optional-locks",*args],cwd=ROOT,
                                           stderr=subprocess.DEVNULL).strip()
        try:
            base = git("rev-parse","HEAD").decode()
            dirty = bool(git("status","--porcelain","--","core","games", "assets", "requirements.txt"))
            if not dirty:
                commit = base
        except (OSError,subprocess.CalledProcessError):
            pass
    return dict(sourceCommit=commit,baseCommit=base,dirty=dirty,
                platform=platform.system()+"-"+platform.machine(),
                dependencies={k:version(k) for k in ("mujoco","numpy")},
                requirementsHash=hashlib.sha256((ROOT/"requirements.txt").read_bytes()).hexdigest())


def snapshot_characters(stage, bots):
    """Pin asset bytes, display names and colours separately from strategy IDs."""
    registry = {c["id"]:c for c in read_json(ROOT/"assets/characters/roster.json")}
    result = {}
    for bot in bots:
        c = registry.get(bot.get("character",bot["id"]))
        if c is None:
            continue
        item = dict(c)
        if "model" in c:
            name = c["model"]
            if not SLUG.fullmatch(name):
                raise ValueError(f"无效角色模型 {name}")
            src = ROOT/"web/public/characters"/(name+".glb")
            if not src.is_file():
                raise ValueError(f"角色模型不存在 {src.name}")
            raw = src.read_bytes()
            item["asset"] = hashlib.sha256(raw).hexdigest()+".glb"
            dest = stage/"models"
            dest.mkdir(exist_ok=True)
            (dest/item["asset"]).write_bytes(raw)
            for doc in ("CREDITS.md","LICENSE.txt"):
                if not (dest/doc).exists():
                    (dest/doc).write_bytes((src.parent/doc).read_bytes())
        result[bot["id"]] = item
    return result
