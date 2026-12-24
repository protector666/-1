import importlib
import pytest

g=importlib.import_module("games.arcade.hex-a-gone.engine_v2")


def arena(mode):
    e=g.Engine(42,["a","b","c","d"],mode)
    for p,(q,r) in zip(e.players,[(0,0),(1,0),(-3,0),(0,-3)]):
        p.update(q=q,r=r)
    return e


def test_dive_and_recovery_even_on_cracking_tile():
    e=arena("classic")
    p=e.players[0]
    e.board[2][g.INDEX[3,0]]=2
    events=e.step({0:{"type":"DIVE","dir":0}})
    assert p["q"]==3 and p["recovery"]==1 and p["cd"]==4
    assert any(v["type"]=="dive" for v in events)
    assert not g.validate({"type":"MOVE","dir":1},p)
    e.step({})
    assert p["layer"]==1 and p["recovery"]==0 and p["cd"]==3


def test_bridge_connects_through_only_one_row_and_valid_spawns():
    for seed in range(30):
        e=g.Engine(seed,list(range(8)),"bridge")
        assert all(e.board[2][g.INDEX[p["q"],p["r"]]]==3 for p in e.players)
        assert e.board[2][g.INDEX[0,0]] and not e.board[2][g.INDEX[0,1]]
        assert e.board[1]==[3]*91


def test_grab_freezes_both_and_protects_two_rounds():
    e=arena("grab")
    events=e.step({0:{"type":"GRAB","dir":0},1:{"type":"DIVE","dir":0}})
    assert {"type":"grab","seat":0,"target":1} in events
    a,b=e.players[:2]
    assert (a["q"],b["q"],b["cd"])==(0,1,0)
    for remaining in (2,1):
        assert a["grabCd"]==b["grabCd"]==remaining
        assert not g.validate({"type":"GRAB","dir":0},b)
        e.step({})
    assert a["grabCd"]==b["grabCd"]==0


def test_ice_retains_unoccupied_damage_and_breaks_at_third_contact():
    e=arena("ice");p=e.players[0];p["layer"]=1
    cell=g.INDEX[0,0]
    e.step({});assert e.board[1][cell]==2
    e.step({0:{"type":"MOVE","dir":0}});assert e.board[1][cell]==2
    e.step({0:{"type":"MOVE","dir":3}});assert e.board[1][cell]==1
    events=e.step({})
    assert e.board[1][cell]==0 and p["layer"]==0
    assert any(v["type"]=="ice" and v["left"]==0 for v in events)


def test_roller_turns_wraps_and_eliminates_on_slope():
    e=arena("roller");p=e.players[0]
    assert not any(e.board[1]) and not any(e.board[2])
    assert g.roller_position(0,6)==(6,-5)
    e.tick=5;p.update(q=0,r=1)
    assert g.on_drum(p["r"],5) and not g.on_drum(p["r"],6)
    e.step({})
    assert p["reason"]=="rotation"


@pytest.mark.parametrize("mode",g.MODES)
def test_protocol_and_determinism(mode):
    e,f=arena(mode),arena(mode)
    assert e.observation()["protocol"]==2 and e.observation()["mode"]==mode
    while not e.done:
        assert e.step({})==f.step({})
    assert e.frame()==f.frame() and e.standings()==f.standings()
