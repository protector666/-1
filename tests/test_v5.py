"""V5 gameplay regressions and the archived, strategy-matched control pair."""
import importlib
from math import cos, tau
import pytest
from core.registry import discover, read_json

game = importlib.import_module("games.arcade.hex-a-gone.engine")
root = discover()["hex-a-gone"][0] / "results" / "seasons"


def clip(key, n):
    return read_json(root / key / "replays" / f"match-{n:04}.json")


@pytest.mark.parametrize("swap", [False, True])
def test_backface_gives_no_impulse_or_support_even_after_seat_swap(swap):
    # Start inside the hollow drum. Compare to the exact same fall with all bricks removed.
    tiles = {i: (0, q, r) for i, (q, r) in enumerate(game.CELLS)}
    starts = [(-.28, 0, -.8), (.28, 0, -.8)][:: -1 if swap else 1]
    solid, empty = [game.World(tiles, starts, drum=True) for _ in range(2)]
    for k in tiles:
        empty.remove(k)
    for _ in range(48):
        events = solid.advance()
        empty.advance()
        assert not any(e["type"] in {"plant", "recover", "land"} for e in events)
        for i in range(2):
            assert not solid.runners[i].load and not solid.jump(i)
            assert solid.position(i) == pytest.approx(empty.position(i), abs=1e-8)
            assert solid.velocity(i) == pytest.approx(empty.velocity(i), abs=1e-8)
    assert solid.position(0)[2] < -4.3


@pytest.mark.parametrize("row", [-1, 1])
def test_v5_outer_face_supports_slope_and_inertia(row):
    tiles = {i: (0,q,r) for i,(q,r) in enumerate(game.CELLS)}
    x,z,y,_ = game.tile_pose(0,0,row,True)
    world = game.World(tiles, [(x,z,y+.008)], True)
    for _ in range(16):
        world.advance()
    p = game.pose(world,0)
    assert p["grounded"] and p["slope"] * row > .25
    v = world.velocity(0).copy()
    assert world.jump(0) and world.velocity(0)[:2] == pytest.approx(v[:2])


def test_roller_fall_and_archive_dispatch():
    old,new = [clip(k,3) for k in ("eeb0cf2022f980307d06","39b361106356ad42701f")]
    assert old["seats"] == new["seats"] and old["seed"] == new["seed"]
    assert old["frames"][189]["players"][3]["canJump"]
    assert new["frames"][192]["players"][3]["out"] == 192
    for r in [old,new]:
        assert game.replay_engine(r).protocol == int(r["version"][0])
    for i in range(1,5):
        for f in clip("39b361106356ad42701f", i)["frames"]:
            for p in f["players"]:
                if p["grounded"]:
                    for k in p["support"]:
                        if k >= 0:
                            assert cos(tau * game.CELLS[k][1]/11 + f["drumAngle"]) > 0


def test_depart_does_not_change_bridge_verdict():
    old,new = [clip(k,4) for k in ("b544d98515525cfc4f65","7d8d4798343bcea7e3ab")]
    assert old["standings"] == new["standings"]
    assert old["ticks"] == new["ticks"]
    for a,b in zip(old["frames"],new["frames"]):
        assert a["players"] == b["players"] and a["actions"] == b["actions"]
    assert old["frames"][100]["events"][0]["type"] == "miss"
    assert new["frames"][100]["events"][0]["type"] == "depart"
    assert new["frames"][134]["players"][0]["support"] == [214,214]
