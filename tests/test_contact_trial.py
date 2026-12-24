import importlib

g = importlib.import_module("games.arcade.hex-a-gone.contact_trial")


def test_three_on_one_brick_contact_and_recovery_pair():
    snapshots = {}
    for adjacent in (False, True):
        before = []

        def sample(world, events):
            if world.tick <= 31:
                before.append([world.position(i) for i in range(3)])
            if world.tick == 25:
                assert all(p.grounded and set(p.load) == {g.INDEX[0, 0]} for p in world.runners)

        world, history = g.trial(adjacent, sample)
        snapshots[adjacent] = before
        outer = [e for t, e in history if e.get("seat") == 0 and t > 30]
        hits = [e["seats"] for t, e in history if e["type"] == "collision"]
        assert hits[:2] == [[1, 2], [0, 1]]
        assert any(e["type"] == "imbalance" for e in outer)
        if adjacent:
            assert {"type": "plant", "seat": 0, "tile": g.INDEX[1, 0]} in outer
            assert any(e["type"] == "recover" for e in outer)
            assert abs(world.position(0)[2]) < 0.01 and world.runners[0].grounded
        else:
            assert any(e["type"] == "miss" for e in outer)
            assert world.position(0)[2] < -3 and not world.runners[0].grounded
        assert world.runners[1].grounded and world.runners[2].grounded
    assert snapshots[False] == snapshots[True]
