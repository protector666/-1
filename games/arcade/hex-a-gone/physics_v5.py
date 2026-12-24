"""One-sided drum and precise recovery outcomes. World axes here are X, Z, up."""
from math import cos, sin, tau

import mujoco as mj

from .physics import DRUM_RADIUS
from .physics_v4 import World as PoseWorld


class World(PoseWorld):
    def _substep(self):
        if not self.drum:
            return super()._substep()
        # Narrow phase has computed the exact contact points at the current axle angle.
        # Reject the underside BEFORE solving, including torso contacts. Filtering
        # only the reported foot loads would leave an invisible second floor.
        m, d = self.model, self.data
        mj.mj_step1(m, d)
        changed = False
        for c in d.contact:
            a, b = int(c.geom1), int(c.geom2)
            if a not in self.tiles and b not in self.tiles:
                continue
            tile, other, sign = (a, b, 1) if a in self.tiles else (b, a, -1)
            angle = tau * self.tile_cells[self.tiles[tile]][2] / 11 - d.qpos[0]
            s, up = sin(angle), cos(angle)
            # Contact position is the midpoint of the penetrating surface pair.
            # Reconstruct the point on the prism, allowing 2 mm of mesh tolerance.
            dot = sign * (s * c.frame[1] + up * c.frame[2])
            plane = s * c.pos[1] + up * c.pos[2] - 0.5 * c.dist * dot
            center = s * d.geom_xpos[other, 1] + up * d.geom_xpos[other, 2]
            if up <= 0 or dot <= 0 or plane < DRUM_RADIUS - 0.002 or center <= DRUM_RADIUS:
                c.exclude = 1
                changed = True
        if changed:
            mj.mj_makeConstraint(m, d)
            mj.mj_island(m, d)
            mj.mj_projectConstraint(m, d)
            mj.mj_referenceConstraint(m, d)
        mj.mj_step2(m, d)

    def advance(self):
        events = super().advance()
        for e in events:
            if e["type"] != "miss":
                continue
            p = self.runners[e["seat"]]
            if p.jumping and p.takeoff >= p.last_step:
                e["type"] = "depart"
                e["planted"] = p.planted
                e["dive"] = bool(p.dive)
            elif p.planted or p.grounded:
                e["type"] = "unsteady"
        return events
