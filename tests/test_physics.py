import importlib
import pytest

g = importlib.import_module("games.arcade.hex-a-gone.engine")


def idle(mode="classic"):
    return g.Engine(5, list("abcd"), mode)


def test_expiry_precedes_contact_and_never_leaves_a_jump_platform():
    e = idle()
    while not e.cracks:
        e.step({})
    deadline = next(iter(e.cracks.values()))
    while e.tick < deadline - 1:
        e.step({})
    assert all(p["grounded"] and not p["canJump"] for p in e.players)
    removed = {v["tile"] for v in e.step({}) if v["type"] == "break"}
    assert len(removed) == 4
    for p in e.players:
        assert not p["grounded"] and set(p["support"]).isdisjoint(removed)
        assert not g.validate({"type": "JUMP", "dir": 0}, p)


def test_jumps_do_not_renew_the_original_deadline():
    e = idle()
    while not e.cracks:
        e.step({})
    key = next(iter(e.cracks))
    deadline = e.cracks[key]
    jumps = 0
    while e.tick < deadline:
        actions = {
            s: {"type": "JUMP", "dir": 0}
            for s in e.decision_seats()
            if e.players[s]["canJump"] and not e.players[s]["cd"]
        }
        jumps += sum(ev["type"] == "jump" for ev in e.step(actions))
        assert key in e.world.disabled or e.cracks[key] == deadline
    assert jumps and key in e.world.disabled


def test_same_ice_landing_with_spawn_swap():
    reports = []
    for swap in (False, True):
        e = idle("ice")
        center = g.CELL_COUNT + g.INDEX[0, 0]
        starts = [(-0.34, 0, 3.75), (0.34, 0, 3.75), (-4, 0, 3.1), (4, 0, 3.1)]
        if swap:
            starts[0], starts[1] = starts[1], starts[0]
        e.world = g.World(e.world.tile_cells, starts)
        e.wear[center] = 3 * e.ice_step - .3
        for p in e.players:
            p["layer"] = 1
        e._snapshot()
        for n in range(60):
            events = e.step({})
            if center in e.world.disabled:
                break
        assert center in e.world.disabled
        assert (
            len(
                [
                    v
                    for v in events
                    if v["type"] == "ice" and v["index"] == g.INDEX[0, 0] and v["left"] == 0
                ]
            )
            == 1
        )
        assert all(not p["grounded"] for p in e.players[:2])
        trajectory = []
        for _ in range(30):
            e.step({})
            trajectory.append(sorted((p["x"], p["y"], p["z"], p["alive"]) for p in e.players[:2]))
        reports.append((n, trajectory))
    assert reports[0][0] == reports[1][0]
    for original, swapped in zip(reports[0][1], reports[1][1]):
        for first, second in zip(original, swapped):
            assert first[:3] == pytest.approx(second[:3], abs=1e-4, rel=0)
            assert first[3] == second[3]


@pytest.mark.parametrize("mode", g.MODES)
def test_independent_decision_phases_and_motion(mode):
    e = g.Engine(21, list("abcdefgh"), mode)
    slots = {}
    samples = []
    for _ in range(24):
        due = e.decision_seats()
        assert len(due) <= 1
        for s in due:
            slots.setdefault(s, []).append(e.tick)
        e.step({s: {"type": "MOVE", "dir": 3} for s in due})
        samples.append(e.players[0]["x"])
    assert len(slots) == 8 and all(b - a == 12 for a, b in slots.values())
    assert len({a for a, b in slots.values()}) == 8
    assert len(set(samples[-10:])) > 6


def test_drum_transfers_tangential_velocity_and_jump_retains_it():
    e = idle("roller")
    for _ in range(12):
        e.step({})
    i = next(i for i, r in enumerate(e.world.runners) if r.grounded)
    v = e.world.velocity(i).copy()
    assert abs(v[1]) > 0.15 and e.world.jump(i)
    assert e.world.velocity(i)[:2] == pytest.approx(v[:2])


def test_touchdown_on_the_expiry_frame_gets_no_impulse_from_the_removed_brick():
    results = []
    for expires in (False, True):
        e = idle()
        key = 2 * g.CELL_COUNT + g.INDEX[0, 0]
        starts = [(0, 0, 6.204), (-3, 0, 6.2), (0, -3, 6.2), (3, 0, 6.2)]
        e.world = g.World(e.world.tile_cells, starts)
        e.world.velocity(0)[2] = -2
        if expires:
            e.cracks[key] = 1
        e.step({})
        results.append((e.world.runners[0].load.copy(), e.players[0]["vy"]))
    assert key in results[0][0] and key not in results[1][0]
    assert results[1][1] < -2 and results[0][1] > results[1][1]


def test_each_foot_can_support_a_different_tile():
    tiles = {45: (0, 0, 0), 56: (0, 1, 0)}
    world = g.World(tiles, [(g.ROOT3 / 2, 0, 0.005)])
    for _ in range(30):
        world.advance()
    runner = world.runners[0]
    assert [max(foot, key=foot.get) for foot in runner.contacts] == [45, 56]
    assert runner.load[45] == pytest.approx(runner.load[56], rel=0.12)


def test_a_jump_can_clear_a_body_but_a_low_dive_transfers_impulse():
    contacts = []
    for height in (0.02, 1.65):
        world = g.World({45: (0, 0, 0)}, [(-0.9, 0, height), (0.02, 0, 0.002)])
        world.runners[0].drive = False
        world.velocity(0)[0] = 7
        first = [ev for _ in range(8) for ev in world.advance() if ev["type"] == "collision"]
        contacts.append(first)
    assert contacts[0] and not contacts[1]


def test_releasing_a_grab_removes_all_three_components_of_tether_force():
    world = g.World({45: (0, 0, 0)}, [(-0.35, 0, 0), (0.35, 0, 0.22)])
    world.hold(0, 1)
    for _ in range(16):
        world.advance()
    assert not world.grabs
    assert all(world.data.qfrc_applied[p.dof + 2] == 0 for p in world.runners)
