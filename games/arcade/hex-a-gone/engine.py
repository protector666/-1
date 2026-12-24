"""EP01 v6 referee. Only the ice layer and the roller use new parameters."""
from . import engine_v5
from .engine_v5 import (
    CELLS, CELL_COUNT, DIRECTIONS, DT, G, HEIGHT, HZ, INDEX, MAX_TICKS,
    MODES, MOVE_DIR, PERIOD, ROOT3, STRIDE_SPEED, highlights, nearest, planar,
    ring, tile_pose, validate, pose,
)


class World(engine_v5.World):
    drum_speed = 0.23


class Engine(engine_v5.Engine):
    world_type = World
    protocol = 6
    ice_step = 4

    @property
    def brick_lifetime(self):
        return 300 if self.drum else super().brick_lifetime

    def _snapshot(self):
        super()._snapshot()
        self._frame.update(
            drumSpeed=self.world.drum_speed if self.drum else 0,
            brickLifetime=self.brick_lifetime,
            iceStep=self.ice_step if self.mode == "ice" else 0,
            iceRemaining={
                str(k): round(3 * self.ice_step - wear, 4)
                for k, wear in self.wear.items() if k not in self.world.disabled
            },
        )


def replay_engine(record):
    if record["version"] == "6.0.0":
        return Engine(record["seed"], record["seats"], record["mode"])
    return engine_v5.replay_engine(record)
