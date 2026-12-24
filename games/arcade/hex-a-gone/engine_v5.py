"""EP01 v5. Historical matches always select their original referee."""
from . import engine_v3, engine_v4
from .engine_v4 import (
    CELLS, CELL_COUNT, DIRECTIONS, DT, G, HEIGHT, HZ, INDEX, MAX_TICKS,
    MODES, MOVE_DIR, PERIOD, ROOT3, STRIDE_SPEED, nearest, planar, ring,
    tile_pose, validate, pose,
)
from .physics_v5 import World


class Engine(engine_v4.Engine):
    world_type = World
    protocol = 5

    def _snapshot(self):
        super()._snapshot()
        self._frame["expires"] = {str(k): t for k, t in self.cracks.items()}


def highlights(frames):
    marks = engine_v3.highlights(frames)
    end = marks.pop()
    last = {}
    names = {"depart": "主动离地", "unsteady": "救步未稳"}
    for f in frames:
        for e in f["events"]:
            name = names.get(e["type"])
            if name and f["tick"] - last.get(name, -HZ) >= HZ:
                marks.append(dict(tick=f["tick"], tag=name))
                last[name] = f["tick"]
    return sorted(marks, key=lambda m: m["tick"]) + [end]


def replay_engine(record):
    if record["version"] == "5.0.0":
        return Engine(record["seed"], record["seats"], record["mode"])
    return engine_v4.replay_engine(record)
