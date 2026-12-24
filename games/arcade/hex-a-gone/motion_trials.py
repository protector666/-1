"""Reproducible v4 movement trials. These recordings never enter tournament standings."""

from math import pi
import mujoco

from .engine_v3 import INDEX
from .physics_v4 import World, pose


def record(name, world, duration, control, side=False):
    row = "".join("3" if i in world.tile_cells else "0" for i in range(91))
    frames = []
    skins = ("space_maximizer", "island_cutter", "random_walker")
    for tick in range(duration + 1):
        events = []
        if tick:
            events.extend(control(world, tick - 1) or [])
            events.extend(world.advance())
        players = [
            dict(seat=i, bot=skins[i], alive=True, layer=0, q=0, r=0, cd=0, **pose(world, i))
            for i in range(len(world.runners))
        ]
        frames.append(
            dict(
                tick=tick,
                stepHz=60,
                mode="classic",
                players=players,
                tiles=[row, "0" * 91, "0" * 91],
                actions={},
                events=events,
            )
        )
    return dict(
        id=name,
        trial=True,
        sideView=side,
        version="4.0.0",
        game="hex-a-gone",
        mode="classic",
        stepHz=60,
        ticks=duration,
        frames=frames,
        marks=[],
        standings=[],
    )


def jump_trial(style):
    moving = style != "standing"
    tiles = {INDEX[q, 0]: (0, q, 0) for q in range(-4, 6)}
    world = World(tiles, [(-1.4 if moving else 0, 0, 0.006)])
    world.runners[0].heading = pi / 2

    def control(w, tick):
        p = w.runners[0]
        if tick == 12 and moving:
            p.wish = (3.55, 0)
        if tick == 48:
            assert p.grounded and set(p.load) == {INDEX[0, 0]}
            assert w.jump(0, style == "dive")
            return [dict(type="dive" if style == "dive" else "jump", seat=0)]
        if tick == 99:
            p.wish = (0, 0)

    return record(style, world, 135, control, side=True)


def crowd_trial(adjacent, swapped=False):
    tiles = {INDEX[0, 0]: (0, 0, 0)}
    if adjacent:
        tiles[INDEX[1, 0]] = (0, 1, 0)
    starts = [(0.71, 0, 0.20), (0.075, 0, 0.006), (-0.53, -0.16, 0.006)]
    outer, middle, rear = (2, 1, 0) if swapped else (0, 1, 2)
    world = World(tiles, [starts[i] for i in (outer, middle, rear)])
    # Enter on one sole. Only initial orientation is set, all subsequent contact is solved.
    p = world.runners[outer]
    world.data.qpos[p.pos + 4] = -0.30
    mujoco.mj_forward(world.model, world.data)

    def control(w, tick):
        if tick == 14:
            w.velocity(rear)[0] = 6.8
            w.runners[rear].wish = (6.8, 0)
        if tick == 29:
            w.runners[rear].wish = (0, 0)

    return record("adjacent" if adjacent else "gap", world, 110, control)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from core.registry import write_json

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--group", choices=("jumps", "contact"), default="jumps")
    args = cli.parse_args()
    recordings = (
        {s: jump_trial(s) for s in ("standing", "running", "dive")}
        if args.group == "jumps"
        else {
            name: crowd_trial(adjacent) for name, adjacent in (("adjacent", True), ("gap", False))
        }
    )
    write_json(args.output, recordings)
