"""The archive must also be useful for a game that did not make the highlights."""
import gzip
import hashlib
from importlib import import_module
import json
import pytest

from core.registry import discover, read_json, write_json
from core.runner.history import merge_history
from core.runner.ledger import reconstruct, snapshot_characters
from core.runner.tournament import bot_digest, digest

folder,info=discover()["hex-a-gone"]
game=import_module("games.arcade.hex-a-gone.engine")
policy=import_module("games.arcade.hex-a-gone.bots.policy")
fair=import_module("games.arcade.hex-a-gone.fairness")


def test_shared_code_changes_identity(tmp_path):
    team=tmp_path/"team"
    team.mkdir()
    (team/"bot.py").write_text("import policy")
    shared=tmp_path/"policy.py"
    shared.write_text("version=1")
    before=bot_digest(team)
    shared.write_text("version=2")
    assert bot_digest(team)!=before


def test_alias_uses_registered_model(tmp_path):
    names=snapshot_characters(tmp_path,[dict(id="fifth",character="island_cutter")])
    pinned=names["fifth"]
    assert pinned["id"]=="island_cutter" and pinned["model"]=="fable"
    data=(tmp_path/"models"/pinned["asset"]).read_bytes()
    assert hashlib.sha256(data).hexdigest()+".glb"==pinned["asset"]


def test_clean_exports_merge_history_without_changing_current(tmp_path):
    roots=[tmp_path/name for name in ["a","b","c"]]
    keys=[]
    for i,root in enumerate(roots):
        pending=root/"game"/"season"
        write_json(pending/"season.json",dict(game="game",version="1.0.0",seed=i))
        key=digest(pending.glob("*"),pending)[:20]
        keys.append(key)
        pending.rename(pending.parent/key)
        write_json(root/"games.json",[dict(id="game",season=key,seasons=[dict(season=key,version="1.0.0")])])
    merge_history(roots[1],[roots[0]])
    merge_history(roots[2],[roots[1],roots[0]])
    catalog=read_json(roots[2]/"games.json")[0]
    assert catalog["season"]==keys[-1]
    assert [r["season"] for r in catalog["seasons"]]==keys[::-1]
    assert read_json(roots[2]/"game"/keys[0]/"season.json")["seed"]==0
    (roots[2]/"game"/keys[1]/"season.json").write_text("{}")
    with pytest.raises(ValueError):
        merge_history(roots[0],[roots[2]])


def test_house_policies_use_real_v5_observations():
    g=import_module("games.arcade.hex-a-gone.engine_v5").Engine(4101,list(fair.ROSTER)*2,"bridge")
    for _ in range(8):
        g.step({})
    observation=json.loads(json.dumps(g.observation()))
    assert observation["protocol"]==5 and observation["expires"]
    for i,style in enumerate(fair.ROSTER):
        obs=dict(observation,you=i)
        a=policy.decide(style,obs)
        assert game.validate(a,obs["players"][i])
        assert a==fair.play(style,obs)


def test_strategy_experiment_rotates_phase_only():
    a,b=[fair.trial(("roller",4101,0,variant)) for variant in ("base","phase")]
    slots=lambda m:[(s["policy"],s["phase"]) for s in sorted(m["rows"],key=lambda r:r["seat"])]
    assert [i[0] for i in slots(a)]==[i[0] for i in slots(b)]
    before=[i[1] for i in slots(a)]
    assert [i[1] for i in slots(b)]==before[1:]+before[:1]


def test_log_reconstructs_nonselected_game_and_fault(tmp_path):
    from core.runner.ledger import save_inputs
    g=game.Engine(4101,list(fair.ROSTER),"roller")
    frames=[g.frame()]
    bad=None
    while not g.done:
        controls={i:{"type":"STAY"} for i in g.decision_seats()}
        faults={}
        if controls and bad is None:
            bad=next(iter(controls))
            faults={bad:"timeout"}
        events=g.step(controls,faults)
        frames.append(dict(**g.frame(),events=events,actions=controls))
    record=dict(id="match-0001",version=info["version"],seed=4101,seats=list(fair.ROSTER),mode="roller",
                standings=g.standings(),ticks=g.tick,faults={"timeout":1},stepHz=60)
    write_json(tmp_path/"season.json",{"game":"hex-a-gone"})
    (tmp_path/"games.jsonl.gz").write_bytes(gzip.compress(json.dumps(record).encode()))
    save_inputs(tmp_path,dict(**record,frames=frames))
    rebuilt=reconstruct(tmp_path,record["id"])
    assert rebuilt["frames"][1:]==frames[1:]
    assert rebuilt["standings"]==record["standings"]


def test_fifth_id_plays_with_its_chosen_character(tmp_path,monkeypatch):
    import shutil
    import subprocess
    from core.runner import tournament
    copy=tmp_path/"hex-a-gone"
    shutil.copytree(folder/"bots",copy/"bots",ignore=shutil.ignore_patterns("__pycache__"))
    fifth=copy/"bots"/"fifth"
    shutil.copytree(copy/"bots"/"edge_conserver",fifth)
    meta=read_json(fifth/"meta.json")
    write_json(fifth/"meta.json",dict(meta,id="fifth",character="island_cutter"))
    monkeypatch.setattr(tournament,"discover",lambda:{"hex-a-gone":(copy,info)})
    season=tournament.run("hex-a-gone",matches=1,players=5,workers=1,seed=4101,mode="roller",keep=1)
    replay=season/"replays/match-0001.json.gz"
    raw=read_json(replay)
    assert "fifth" in raw["seats"] and not raw["faults"]
    assert raw["characters"]["fifth"]["model"]=="fable"
    target=tmp_path/"frames.json"
    subprocess.run(["node","production/bake.mjs",str(replay),str(target)],check=True)
    models=read_json(target)["models"]
    assert models["fifth"]==models["island_cutter"]!=models["edge_conserver"]
    assert reconstruct(season,"match-0001")["standings"]==raw["standings"]
