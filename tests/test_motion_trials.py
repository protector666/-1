import importlib
from math import degrees
from math import pi

import pytest

trials = importlib.import_module("games.arcade.hex-a-gone.motion_trials")
game = importlib.import_module("games.arcade.hex-a-gone.engine")


def test_fixed_side_camera_three_launches():
    records = [trials.jump_trial(s) for s in ("standing", "running", "dive")]
    angles, heights = [], []
    for r in records:
        assert r["sideView"] and r["frames"][49]["events"][0]["type"] in ("jump", "dive")
        assert 45 in r["frames"][48]["players"][0]["support"]
        sample = r["frames"][63]["players"][0]
        assert not sample["grounded"] and sample["jumpAge"] > 0
        angles.append(degrees(sample["lean"][1]))
        heights.append(max(f["players"][0]["y"] for f in r["frames"]))
        assert any(e["type"] == "land" for f in r["frames"][49:] for e in f["events"])
    assert abs(angles[0]) < 1 and 8 < angles[1] < 17 and angles[2] > 35
    assert heights[1] > heights[2] + 0.4


@pytest.mark.parametrize("adjacent", (False, True))
def test_glancing_contact_single_foot_and_swapped_seats(adjacent):
    results = []
    for swapped in (False, True):
        frames = trials.crowd_trial(adjacent, swapped)["frames"]
        outer, middle, rear = (2, 1, 0) if swapped else (0, 1, 2)
        events = [(f["tick"], e) for f in frames for e in f["events"]]
        land = next(t for t, e in events if e["type"] == "land" and e["seat"] == outer)
        assert sum(k >= 0 for k in frames[land]["players"][outer]["support"]) == 1
        assert all(45 in p["support"] for p in frames[14]["players"])
        hits = [(t, set(e["seats"])) for t, e in events if e["type"] == "collision"]
        assert [pair for _, pair in hits[:2]] == [{middle, rear}, {outer, middle}]
        expected = "recover" if adjacent else "miss"
        outcome = next(t for t, e in events if e.get("seat") == outer and e["type"] == expected)
        planted = [e["tile"] for _, e in events if e.get("seat") == outer and e["type"] == "plant"]
        assert planted == ([56] if adjacent else [])
        final = frames[-1]["players"]
        assert final[middle]["grounded"] and final[rear]["grounded"]
        assert final[outer]["grounded"] == adjacent
        assert final[outer]["y"] > -0.05 if adjacent else final[outer]["y"] < -3
        results.append((land, [t for t, _ in hits], outcome))
    assert results[0] == results[1]


@pytest.mark.parametrize("target", [0.0, -3.55])
def test_stop_and_reverse_plant_before_changing_direction(target):
    lane = {game.INDEX[q, 0]: (0, q, 0) for q in range(-4, 5)}
    world = trials.World(lane, [(-1.4, 0, 0.006)])
    p = world.runners[0]
    p.heading = pi / 2
    for tick in range(52):
        if tick == 12:
            p.wish = (3.55, 0.0)
        world.advance()
    assert world.velocity(0)[0] > 2.5
    p.wish = (target, 0.0)
    if target:
        p.heading = -pi / 2
    seen_plant = seen_lean = False
    for _ in range(34):
        world.advance()
        vx = world.velocity(0)[0]
        seen_plant |= bool(vx > 0 and p.brake and world.data.qpos[p.foot_pos[p.brace_side]] > 0.05)
        seen_lean |= bool(vx > 0.4 and world.data.qpos[p.pos + 4] < -0.05)
    assert seen_plant and seen_lean
    assert vx < -2.5 if target else abs(vx) < 0.15


@pytest.mark.parametrize("row", [-1, 1])
def test_roller_compensates_uphill_only_with_support(row):
    tiles = {game.INDEX[q, r]: (0, q, r) for q, r in game.CELLS}
    x, s, h, _ = game.tile_pose(0, 0, row, True)
    world = trials.World(tiles, [(x, s, h + 0.008)], drum=True)
    for _ in range(16):
        world.advance()
    p = trials.pose(world, 0)
    assert p["grounded"] and p["slope"] * row > 0.25 and p["lean"][0] * row > 0.08
    incoming = world.velocity(0).copy()
    assert world.jump(0) and world.velocity(0)[:2] == pytest.approx(incoming[:2])
    assert trials.pose(world, 0)["slope"] == 0


def test_glancing_impulses_deflect_to_opposite_sides():
    sideways = []
    for offset in (0.0, 0.20, -0.20):
        world = trials.World(
            {45: (0, 0, 0), 56: (0, 1, 0)}, [(-0.75, offset, 0.005), (0.2, 0, 0.005)]
        )
        for _ in range(15):
            world.advance()
        world.velocity(0)[0] = 5.6
        for _ in range(12):
            world.advance()
        sideways.append(world.position(1)[1])
    assert abs(sideways[0]) < 0.001 and sideways[1] < -0.01 and sideways[2] > 0.01
