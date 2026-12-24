"""Matched A/B contact trial. Only the adjacent recovery brick differs."""

from .physics import World
from .engine_v1 import INDEX


def trial(with_landing, capture=None):
    tiles = {INDEX[0, 0]: (0, 0, 0)}
    if with_landing:
        tiles[INDEX[1, 0]] = (0, 1, 0)
    world = World(tiles, [(0.65, 0, 0.006), (0.075, 0, 0.006), (-0.53, 0, 0.006)])
    history = []
    if capture:
        capture(world, [])
    for tick in range(121):
        if tick == 30:
            world.velocity(2)[0] = 5.8
            world.runners[2].wish = (5.8, 0.0)
        if tick == 45:
            world.runners[2].wish = (0.0, 0.0)
        events = world.advance()
        history.extend((world.tick, e) for e in events)
        if capture:
            capture(world, events)
    return world, history


def recording(adjacent):
    from .engine_v3 import pose

    frames = []
    bots = ["space_maximizer", "island_cutter", "random_walker"]

    def capture(world, events):
        row = "".join("3" if i in world.tile_cells else "0" for i in range(91))
        players = [
            dict(seat=i, bot=bot, alive=True, layer=0, q=0, r=0, cd=0, **pose(world, i))
            for i, bot in enumerate(bots)
        ]
        frames.append(
            dict(
                tick=world.tick,
                stepHz=60,
                players=players,
                tiles=[row, "0" * 91, "0" * 91],
                actions={},
                events=events,
            )
        )

    trial(adjacent, capture)
    return dict(
        id="trial-0001" if adjacent else "trial-0002",
        trial=True,
        version="3.0.0",
        game="hex-a-gone",
        mode="classic",
        stepHz=60,
        ticks=len(frames) - 1,
        frames=frames,
        marks=[],
        standings=[],
    )


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from core.registry import write_json

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    opts = cli.parse_args()
    write_json(opts.output, {"adjacent": recording(True), "gap": recording(False)})
