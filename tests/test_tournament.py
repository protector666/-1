import gzip
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import pytest

from core.adapters.bot_process import BotProcess
from core.registry import ROOT, discover, entrants, game_module, new_game, read_json
from core.runner.tournament import match
from core.scoring.ratings import score


def test_scaffold_and_registry(tmp_path):
    folder=new_game("puzzle","tile-test","测试",tmp_path)
    assert discover(tmp_path)["tile-test"][1]["status"]=="draft"
    assert (folder/"RULES.md").exists()
    with pytest.raises(ValueError):
        new_game("other","tile-test","重复",tmp_path)
    with pytest.raises(ValueError):
        new_game("../escape","other","无效",tmp_path)


def test_new_game_cli(tmp_path):
    import shutil
    shutil.copytree(ROOT/"core", tmp_path/"core")
    cmd=[sys.executable,"-m","core.cli","new-game","--id","sample","--category","arcade","--name","Demo"]
    subprocess.run(cmd,cwd=tmp_path,check=True,capture_output=True)
    assert discover(tmp_path)["sample"][1]["name"]=="Demo"


def probe(tmp_path, body):
    script=tmp_path/"bot.py"
    script.write_text("import sys,time\nprint('{\"ready\":1}',flush=True)\nfor line in sys.stdin:\n    "+body+"\n",encoding="utf-8")
    return BotProcess(tmp_path,{"command":["{python}","-u","bot.py"]},timeout=.05)


def test_timeout_drops_late_responses(tmp_path):
    bot=probe(tmp_path,"time.sleep(.22); print('{}',flush=True)")
    try:
        errors=[bot.decide({})[1] for _ in range(3)]
        assert errors==["timeout","timeout","timeout_limit"]
        assert bot.process is None
    finally:
        bot.close()


@pytest.mark.parametrize(("body","reason"),[("sys.exit(1)","process_error"),
                                          ("print('bad-json',flush=True)","invalid_json")])
def test_crash_and_invalid_json(tmp_path,body,reason):
    bot=probe(tmp_path,body)
    try:
        assert bot.decide({})==({"type":"STAY"},reason)
    finally:
        bot.close()


def test_real_bot_full_replay_reproduces():
    folder,info=discover()["hex-a-gone"]
    roster={meta["id"]:(p,meta) for p,meta in entrants(folder)}
    order=sorted(roster)[:4]
    module=game_module(info)
    def play():
        return match(module,roster,info["id"],info["version"],77,order,1)
    first=play()
    assert first==play()
    stats,replay=first
    assert not stats["faults"]
    assert len(replay["frames"])==replay["ticks"]+1


def season_archives():
    from core.runner.tournament import archives
    return archives(discover()["hex-a-gone"][0])


@pytest.mark.parametrize("archive",season_archives(),ids=lambda p:p.name)
def test_bundled_season_integrity(archive):
    from core.runner.tournament import digest
    assert digest((p for p in archive.rglob("*") if p.is_file()),archive)[:20]==archive.name
    folder,_=discover()["hex-a-gone"]
    season=read_json(archive/"season.json")
    with gzip.open(archive/"games.jsonl.gz","rt",encoding="utf-8") as stream:
        records=[json.loads(line) for line in stream]
    assert len(records)==season["matches"] and read_json(archive/"leaderboard.json")==score(records)
    n=len(season["bots"])
    for i,record in enumerate(records):
        assert record["seed"]==season["baseSeed"]+i//n
        assert record["seats"][0]==season["bots"][i%n]["id"]
    for pick in read_json(archive/"replays.json"):
        replay=read_json(archive/"replays"/(pick["id"]+".json"))
        assert replay["marks"] and replay["frames"][-1]["tick"]==pick["ticks"]
        assert replay["standings"]==next(record["standings"] for record in records if record["id"]==replay["id"])
        if replay.get("stepHz"):
            for tick,frame in enumerate(replay["frames"]):
                assert frame["tick"]==tick and len(frame["actions"])<=1
                for seat in frame["actions"]:
                    assert frame["players"][int(seat)]["phase"]==(tick-1)%12
                for p in frame["players"]:
                    assert all(math.isfinite(p[k]) for k in ("x","y","z","vx","vy","vz"))
                    if p["grounded"]:
                        assert tick==0 or any(k>=0 and frame["tiles"][k//91][k%91]!="0" for k in p["support"])


def reconstruction_archives():
    # On the CI runner re-integrate the native trajectories it just produced, plus all integer-era games.
    # All immutable archives also pass the independent digest and full-record checks above.
    targets=os.environ.get("ARENA_NATIVE_SEASON_LIST")
    if not targets:return season_archives()
    native={Path(line).resolve() for line in Path(targets).read_text().splitlines() if line}
    available=season_archives()
    if not native or not native.issubset({p.resolve() for p in available}):
        raise ValueError("Could not find the tournaments from this runner")
    return [p for p in available if p.resolve() in native or read_json(p/"season.json")["version"] in ("1.0.0","2.0.0")]


@pytest.mark.parametrize("archive",reconstruction_archives(),ids=lambda p:p.name)
def test_archive_reconstructs_every_selected_frame(archive):
    folder, info = discover()["hex-a-gone"]
    module = game_module(info)
    for summary in read_json(archive/"replays.json"):
        replay = read_json(archive/"replays"/(summary["id"]+".json"))
        engine = module.replay_engine(replay)
        for frame in replay["frames"]:
            if frame["tick"]:
                actions = {int(seat):action for seat,action in frame["actions"].items()}
                faults = {e["seat"]:e["reason"] for e in frame["events"] if e["type"] == "fault"}
                assert engine.step(actions, faults) == frame["events"]
            actual=engine.frame()
            assert actual == {key:frame[key] for key in actual}
        assert engine.done and engine.standings() == replay["standings"]
