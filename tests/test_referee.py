import importlib
import pytest

g = importlib.import_module("games.arcade.hex-a-gone.engine_v2")


def engine():
    return g.Engine(14,["a","b","c","d"])


def test_hex_geometry_and_spawns():
    assert len(g.INDEX) == 91
    assert len(set(g.ring())) == 30
    for n in range(4,9):
        e = g.Engine(3,list(range(n)))
        assert len({(p["q"],p["r"]) for p in e.players}) == n
        assert all((p["q"],p["r"]) in g.ring() for p in e.players)
        assert e.frame()["tiles"] == ["3"*91]*3


def test_tile_countdown_and_chain_fall():
    e = engine()
    p = e.players[0]
    i = g.INDEX[p["q"],p["r"]]
    e.board[1][i] = 0
    e.step({})
    assert e.board[2][i] == 2
    e.step({})
    assert e.board[2][i] == 1
    events = e.step({})
    assert p["layer"] == 0 and e.board[0][i] == 2
    assert {"type":"fall","seat":0,"from":2,"to":0} in events


def test_collision_only_accelerates_once():
    e = engine()
    for p in e.players[:3]:
        p.update(q=0,r=0)
    e.step({})
    assert e.board[2][g.INDEX[0,0]] == 1
    e.step({})
    assert all(p["layer"] == 1 for p in e.players[:3])


def test_jump_over_void_and_four_full_cooldown_ticks():
    e = engine()
    p=e.players[0]
    p.update(q=-2,r=0)
    e.board[2][g.INDEX[-1,0]]=0
    action={"type":"JUMP","dir":0}
    events=e.step({0:action})
    assert {"type":"jump","seat":0,"gap":True} in events
    assert p["q"] == 0 and p["cd"] == 4
    for cd in [3,2,1,0]:
        assert not g.validate(action,p)
        e.step({0:{"type":"MOVE","dir":0}})
        assert p["cd"] == cd
    assert g.validate(action,p)


@pytest.mark.parametrize("bad",[None,[],{"type":"MOVE","dir":True},{"type":"STAY","dir":0},{"type":"JUMP","dir":6}])
def test_invalid_actions_fall_back(bad):
    e=engine()
    assert any(v["reason"] == "invalid_action" for v in e.step({0:bad}) if v["type"] == "fault")


def test_boundary_and_forfeit():
    e=engine()
    e.players[0].update(q=5,r=0)
    e.step({0:{"type":"MOVE","dir":0}}, {1:"timeout_limit"})
    assert e.players[0]["reason"]=="boundary"
    assert e.players[1]["reason"]=="timeout_limit"


def test_simultaneous_last_elimination_has_total_order():
    a,b=engine(),engine()
    for e in (a,b):
        while not e.done:
            e.step({})
        assert not any(p["alive"] for p in e.players)
        assert [r["rank"] for r in e.standings()]==[1,2,3,4]
    assert a.frame()==b.frame() and a.standings()==b.standings()


def test_tick_limit_uses_reachable_area():
    e=engine()
    e.tick=g.MAX_TICKS
    e.players[0].update(q=0,r=0,layer=2)
    e.players[1].update(q=5,r=0,layer=2)
    for p in e.players[2:]:
        p["layer"]=1
    for dq,dr in g.DIRECTIONS:
        e.board[2][g.INDEX[dq,dr]]=0
    assert e.done and e.standings()[0]["seat"]==1
