"""Load-bearing legs and posture control for the fourth edition."""

from math import cos, hypot, pi, sin

from .physics import World as ContactWorld
from .engine_v3 import pose as contact_pose


def limit(value, maximum):
    return max(-maximum, min(maximum, value))


def pose(world, seat):
    p = world.runners[seat]
    return dict(
        **contact_pose(world, seat),
        jumpAge=world.tick - p.takeoff if p.jumping else -1,
        brake=round(float(p.brake), 4),
        compression=round(float(p.compression), 4) if p.grounded else 0.0,
        slope=round(world.support_slope(p), 4)
    )


class World(ContactWorld):
    lifting_feet = True

    def __init__(self, tiles, starts, drum=False):
        super().__init__(tiles, starts, drum)
        for p in self.runners:
            p.launch = (0.0, 0.0)
            p.dive_axis = (0.0, 0.0)
            p.jumping = False
            p.brake = 0.0
            p.brace_side = 0
            p.previous_wish = p.wish
            p.requested_stop = False
            p.compression = 0.0
            p.slope = 0.0

    def jump(self, i, dive=False):
        p = self.runners[i]
        vx, vs, _ = self.velocity(i)
        if not p.load or not super().jump(i, dive):
            return False
        # Capture actual incoming travel before the dive adds its forward impulse.
        p.launch = (limit(float(vx) * 0.073, 0.26), limit(float(vs) * 0.073, 0.26))
        p.dive_axis = (sin(p.heading), cos(p.heading))
        p.jumping = True
        return True

    def _reach(self, i, dx, dy, events):
        p = self.runners[i]
        last_step = p.last_step
        super()._reach(i, dx, dy, events)
        if last_step != p.last_step and sum(map(bool, p.contacts)) == 1:
            p.step_side = int(bool(p.contacts[0]))

    def support_slope(self, p):
        if not self.drum or not p.grounded or not p.load:
            return 0.0
        angle = -float(self.data.qpos[0])
        return sum(
            w * sin(2 * pi * self.tile_cells[k][2] / 11 + angle) for k, w in p.load.items()
        ) / sum(p.load.values())

    def _drive(self, i):
        super()._drive(i)
        p = self.runners[i]
        vel = self.data.qvel
        pos = self.data.qpos
        force = self.data.qfrc_applied
        j = p.dof
        vx, vs, up = vel[j : j + 3]
        relative_s = vs - (self.drum_speed * self.position(i)[2] if self.drum and p.grounded else 0)
        speed = hypot(vx, relative_s)
        forward = (vx / speed, relative_s / speed) if speed > 0.01 else (0.0, 0.0)
        wish = (0.0, 0.0) if p.locked else p.wish
        if wish != p.previous_wish:
            old = p.previous_wish
            p.requested_stop = hypot(*old) > 1 and old[0] * wish[0] + old[1] * wish[1] <= 0
            p.previous_wish = wish
        along = wish[0] * forward[0] + wish[1] * forward[1]
        braking = (
            min(1.0, speed / 2.2)
            if p.grounded and speed > 0.45 and along < 0.12 and not p.stagger
            else 0.0
        )
        if braking and not p.brake:
            feet = self.data.geom_xpos
            p.brace_side = int(
                sum((feet[p.feet[1], k] - feet[p.feet[0], k]) * forward[k] for k in (0, 1)) >= 0
            )
        p.brake = braking
        bracing = p.requested_stop and braking > 0
        if bracing:
            for axis in (0, 1):
                force[j + axis] = limit(force[j + axis], 6.5)
        p.slope = self.support_slope(p)
        air = self.tick - p.takeoff
        if p.dive:
            magnitude = 0.85 * min(1.0, p.dive / 10)
            tx, ts = (v * magnitude for v in p.dive_axis)
        elif p.stagger:
            tx, ts = (v * 0.12 for v in p.step_vector)
        elif p.jumping and not p.grounded:
            # Keep the take-off attitude through ascent, relax as downward speed increases.
            scale = max(0.22, min(1.0, 1.0 + up * 0.17))
            tx, ts = (v * scale for v in p.launch)
        else:
            run = min(0.20, speed * 0.055) if along > 0.12 and p.grounded else 0.0
            tx, ts = (v * (run - 0.33 * braking) for v in forward)
        ts -= 0.38 * p.slope
        for a, aim in enumerate((-ts, tx)):
            angle = pos[p.pos + 3 + a]
            stiffness = 50 if bracing else 27
            force[j + 3 + a] = limit(
                (aim - angle) * stiffness - vel[j + 3 + a] * 3.4, 20 if bracing else 13
            )
        tuck = 0.0
        if p.jumping and not p.grounded:
            tuck = 0.145 * min(1.0, air / 7) * max(0.0, min(1.0, (up + 4) / 4))
        for side, (d, q) in enumerate(zip(p.foot_dofs, p.foot_pos)):
            if braking and side == p.brace_side:
                for k in (0, 1):
                    force[d + k] = limit(
                        (forward[k] * 0.23 * braking - pos[q + k]) * 230 - vel[d + k] * 4, 30
                    )
            # Springs yield independently to ground reaction. Only the loaded leg compresses.
            damping = 28 if p.grounded and vel[d + 2] < 0 else 10
            force[d + 2] = limit(
                (tuck - pos[q + 2]) * 520 - vel[d + 2] * damping - (8.4 if p.grounded else 0), 65
            )

    def advance(self):
        facing = [r.facing for r in self.runners]
        events = super().advance()
        for p, old in zip(self.runners, facing):
            if p.brake > 0.45:
                p.facing = old + (p.facing - old) * (1 - p.brake)
            if p.grounded:
                p.jumping = False
            # Contact-driven squash for the mesh, independent of the collision dimensions.
            travel = max(
                (self.data.qpos[q + 2] for q, foot in zip(p.foot_pos, p.contacts) if foot),
                default=0.0,
            )
            p.compression = max(0.0, min(1.0, travel / 0.105)) if p.grounded else 0.0
        return events
