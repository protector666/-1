"""Check version dispatch, damage, timing, entry separation and real Bot decisions."""
import importlib
import json
import math

import pytest

from core.registry import discover, read_json
from core.runner.tournament import select_roster

game = importlib.import_module("games.arcade.hex-a-gone.engine")
policy = importlib.import_module("games.arcade.hex-a-gone.bots.policy")
names = ["edge_conserver","island_cutter","random_walker","space_maximizer"]
folder, _ = discover()["hex-a-gone"]


@pytest.mark.parametrize("mode", game.MODES)
def test_protocol_and_unchanged_floor_modes(mode):
    v5, v6 = [game.replay_engine(dict(seed=4101,seats=names,mode=mode,version=v))
              for v in ("5.0.0","6.0.0")]
    assert v5.protocol==5 and v6.protocol==6
    assert "drumSpeed" not in v5.frame()
    for tick in range(100):
        obs=json.loads(json.dumps(v6.observation()))
        assert obs["drumSpeed"]==(.23 if mode=="roller" else 0)
        assert obs["brickLifetime"]==(300 if mode=="roller" else 58)
        assert obs["iceStep"]==(4 if mode=="ice" else 0)
        actions={i:policy.decide(names[i],dict(obs,you=i)) for i in v6.decision_seats()}
        assert all(game.validate(a,v6.players[i]) for i,a in actions.items())
        events=v6.step(actions)
        if mode not in ("roller","ice"):
            assert v5.step(actions)==events
            assert all(v6.frame()[k]==v for k,v in v5.frame().items())
        if v6.done:
            break


def test_roller_velocity_and_first_load_expiry_in_real_replay():
    r=read_json(folder/"results/seasons/e6abf62c766bed1a14af/replays/match-0002.json")
    frames=r["frames"]
    assert frames[60]["drumAngle"]==pytest.approx(.23,abs=.002)
    initial=frames[1]["expires"]
    assert len(initial)==8 and set(initial.values())=={301}
    for f in frames[1:301]:
        assert all(f["expires"][k]==301 for k in initial)
    broken={e["tile"] for e in frames[301]["events"] if e["type"]=="break"}
    assert broken==set(map(int,initial))
    assert not any(broken.intersection(p["support"]) for p in frames[301]["players"] if p["alive"])
    for f in frames:
        for p in f["players"]:
            if p["alive"] and p["grounded"]:
                for k in p["support"]:
                    if k>=0:
                        assert math.cos(f["drumAngle"]+game.CELLS[k][1]*math.tau/11)>0


def test_summed_damage_and_remaining_ice():
    e=game.Engine(9,names,"ice")
    k=91+game.INDEX[0,0]
    a,b=e.world.runners[:2]
    a.load={k:10}
    b.load={k:20}
    events=[]
    e._tiles(events)
    expected=(30+2.2*3)/60
    assert e.wear[k]==pytest.approx(expected)
    e._snapshot()
    assert e.observation()["iceRemaining"][str(k)]==pytest.approx(12-expected)
    a.load={k:12}
    b.load={k:12}
    for _ in range(30):
        e._tiles(events)
        if k in e.world.disabled:
            break
    e._snapshot()
    assert [h["left"] for h in events if h["type"]=="ice"]==[2,1,0]
    assert str(k) not in e.observation()["iceRemaining"]
    assert not a.load and not b.load and not a.grounded and not b.grounded


def test_real_entrants_never_silently_get_a_house_opponent(tmp_path):
    for key,kind in (("alpha","entrant"),("beta","entrant"),("coach","baseline")):
        entry=tmp_path/"bots"/key
        entry.mkdir(parents=True)
        (entry/"meta.json").write_text(json.dumps(dict(id=key,kind=kind)))
    assert list(select_roster(tmp_path,entrants_only=True))==["alpha","beta"]
    with pytest.raises(ValueError):
        select_roster(tmp_path,["coach"],entrants_only=True)
    with pytest.raises(ValueError):
        select_roster(tmp_path,["alpha","alpha"])
    with pytest.raises(ValueError):
        select_roster(tmp_path,["missing"])
    assert list(select_roster(folder))==names
    assert set(select_roster(folder,["tempo_duelist","route_planner"]))=={"tempo_duelist","route_planner"}


def test_sample_programs_decide_independently_on_the_same_observation():
    e=game.Engine(17,names,"grab")
    for _ in range(12):
        e.step({})
    obs=json.loads(json.dumps(dict(e.observation(),you=0)))
    a,b=obs["players"][:2]
    b.update(x=a["x"]+.85,y=a["y"],z=a["z"])
    moves=[]
    for name in ("route_planner","tempo_duelist"):
        strategy=importlib.import_module(f"games.arcade.hex-a-gone.bots.{name}.bot")
        action=strategy.choose(obs)
        assert game.validate(action,a)
        moves.append(action["type"])
    assert moves[0]!="GRAB" and moves[1]=="GRAB"
