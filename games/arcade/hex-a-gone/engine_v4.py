"""EP01 v4 tournament entry point and historical referee selection."""

from . import engine_v3
from .engine_v3 import (
    CELLS,
    CELL_COUNT,
    DIRECTIONS,
    DT,
    G,
    HEIGHT,
    HZ,
    INDEX,
    MAX_TICKS,
    MODES,
    MOVE_DIR,
    PERIOD,
    ROOT3,
    STRIDE_SPEED,
    highlights,
    nearest,
    planar,
    ring,
    tile_pose,
    validate,
)
from .physics_v4 import World, pose


class Engine(engine_v3.Engine):
    world_type = World
    sample_pose = staticmethod(pose)
    protocol = 4


def replay_engine(record):
    if record["version"] == "4.0.0":
        return Engine(record["seed"], record["seats"], record["mode"])
    return engine_v3.replay_engine(record)
