"""Headless 3-D contact world. Local coordinates are east, south, up, in metres."""

from dataclasses import dataclass, field
from math import atan2, cos, hypot, pi, sin, sqrt
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

HZ = 60
SUBSTEPS = 4
DT = 1 / HZ
G = 15.0
HEIGHT = 3.1
DRUM_RADIUS = 1.5 / (2 * sin(pi / 11))
DRUM_SPEED = 0.40
BODY_RADIUS = 0.28
HIP = 0.55
ROOT3 = sqrt(3)


def planar(q, r):
    return (ROOT3 * (q + r / 2), 1.5 * r)


def tile_pose(layer, q, r, drum=False, t=0):
    x, s = planar(q, r)
    if drum:
        a = 2 * pi * r / 11 + DRUM_SPEED * t
        return (x, DRUM_RADIUS * sin(a), DRUM_RADIUS * cos(a), -a)
    return (x, s, layer * HEIGHT, 0.0)


def add(node, tag, **attrs):
    return ET.SubElement(node, tag, {k: str(v) for k, v in attrs.items()})


def vector(*args):
    return " ".join(f"{n:.12g}" for n in args)


@dataclass
class Runner:
    body: int
    dof: int
    pos: int
    feet: list
    foot_dofs: list
    foot_pos: list
    wish: tuple = (0.0, 0.0)
    drive: bool = True
    grounded: bool = True
    heading: float = 0.0
    facing: float = 0.0
    lean: float = 0.0
    stride: float = 0.0
    stagger: int = 0
    step_side: int = 0
    step_vector: tuple = (0.0, 0.0)
    planted: bool = False
    takeoff: int = -100
    dive: int = 0
    locked: int = 0
    load: dict = field(default_factory=dict)
    contacts: list = field(default_factory=lambda: [{}, {}])
    last_floor: int = -1
    active: bool = True
    air_frames: int = 0
    single_frames: int = 0
    last_step: int = -100


class World:
    drum_speed = DRUM_SPEED
    lifting_feet = False

    def __init__(self, tiles, starts, drum=False):
        self.drum = drum
        self.tick = 0
        root = ET.Element("mujoco")
        add(root, "compiler", angle="radian")
        add(
            root,
            "option",
            timestep=1 / (HZ * SUBSTEPS),
            gravity=f"0 0 -{G}",
            iterations=28,
            integrator="implicitfast",
        )
        asset = add(root, "asset")
        verts = [
            (cos(pi / 2 + i * pi / 3), sin(pi / 2 + i * pi / 3), h)
            for h in (-0.24, 0)
            for i in range(6)
        ]
        add(asset, "mesh", name="brick", vertex=" ".join(vector(*v) for v in verts))
        world = add(root, "worldbody")
        surface = world
        if drum:
            surface = add(world, "body", name="drum")
            add(surface, "joint", name="axle", type="hinge", axis="1 0 0")
        self.tiles = {}
        for key, (layer, q, r) in tiles.items():
            x, y, z, a = tile_pose(layer, q, r, drum)
            add(
                surface,
                "geom",
                name=f"t{key}",
                type="mesh",
                mesh="brick",
                pos=vector(x, y, z),
                euler=vector(a, 0, 0),
                contype=2,
                conaffinity=5,
                friction=".43 .006 .001",
                mass=10,
            )
        for i, start in enumerate(starts):
            x, y, z = start
            b = add(world, "body", name=f"b{i}", pos=vector(x, y, z + HIP))
            for tag, axis in (
                ("x", "1 0 0"),
                ("y", "0 1 0"),
                ("z", "0 0 1"),
                ("roll", "1 0 0"),
                ("pitch", "0 1 0"),
            ):
                add(
                    b,
                    "joint",
                    name=f"{tag}{i}",
                    type="slide" if len(tag) == 1 else "hinge",
                    axis=axis,
                    damping=0.02 if len(tag) == 1 else 0.25,
                )
            add(
                b,
                "geom",
                name=f"shell{i}",
                type="capsule",
                fromto="0 0 -.235 0 0 .40",
                size=BODY_RADIUS,
                mass=1.0,
                contype=1,
                conaffinity=3,
                friction=".24 .005 .001",
            )
            for side, offset in enumerate((-0.14, 0.14)):
                foot = add(b, "body", name=f"foot{i}_{side}", pos=vector(offset, 0, -HIP + 0.09))
                for axis, direction in enumerate(("1 0 0", "0 1 0")):
                    add(
                        foot,
                        "joint",
                        name=f"s{i}_{side}_{axis}",
                        type="slide",
                        axis=direction,
                        range="-.42 .42",
                        damping=1.1,
                    )
                if self.lifting_feet:
                    add(foot, "joint", name=f"lift{i}_{side}", type="slide", axis="0 0 1",
                        range="-.055 .19", damping=1.6)
                add(
                    foot,
                    "geom",
                    name=f"pad{i}_{side}",
                    type="ellipsoid",
                    size=".145 .155 .09",
                    mass=0.075,
                    contype=4,
                    conaffinity=2,
                    friction=".43 .005 .001",
                )
        self.model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        self.data = mj.MjData(self.model)
        self.tile_geoms = {key: self.model.geom(f"t{key}").id for key in tiles}
        self.tiles = {v: k for k, v in self.tile_geoms.items()}
        self.tile_cells = tiles
        self.disabled = set()
        self.runners = []
        self.pads = {}
        self.shells = {}
        for i in range(len(starts)):
            joint = self.model.joint(f"x{i}")
            foot_j = [self.model.joint(f"s{i}_{side}_0") for side in range(2)]
            ids = [self.model.geom(f"pad{i}_{side}").id for side in range(2)]
            runner = Runner(
                self.model.body(f"b{i}").id,
                int(joint.dofadr[0]),
                int(joint.qposadr[0]),
                ids,
                [int(j.dofadr[0]) for j in foot_j],
                [int(j.qposadr[0]) for j in foot_j],
            )
            self.runners.append(runner)
            self.shells[self.model.geom(f"shell{i}").id] = i
            self.pads.update({g: (i, s) for s, g in enumerate(ids)})
        self.last_hits = {}
        self.grabs = {}
        self.force = np.zeros(6)
        mj.mj_forward(self.model, self.data)

    def position(self, i):
        x, y, z = self.data.xpos[self.runners[i].body]
        return float(x), float(y), float(z - HIP)

    def velocity(self, i):
        j = self.runners[i].dof
        return self.data.qvel[j : j + 3]

    def remove(self, key):
        geom = self.tile_geoms[key]
        self.model.geom_contype[geom] = self.model.geom_conaffinity[geom] = 0
        self.disabled.add(key)

    def jump(self, i, dive=False):
        p = self.runners[i]
        if not p.grounded:
            return False
        v = self.velocity(i)
        # Keep incoming momentum, including the velocity carried by the drum.
        v[2] += 3.9 if dive else 6.0
        if dive:
            v[0] += sin(p.heading) * 2.8
            v[1] += cos(p.heading) * 2.8
            p.dive = 36
        p.grounded = False
        p.takeoff = self.tick
        return True

    def hold(self, i, j):
        delta = self.data.xpos[self.runners[j].body] - self.data.xpos[self.runners[i].body]
        self.grabs[i, j] = delta.copy()
        self.runners[i].locked = self.runners[j].locked = 12

    def _reach(self, i, dx, dy, events):
        p = self.runners[i]
        length = hypot(dx, dy)
        if length < 0.01 or self.tick - p.last_step < 30:
            return
        p.step_vector = (float(dx / length), float(dy / length))
        p.step_side = int(dx >= 0) if abs(dx) > abs(dy) * 0.3 else int(not p.contacts[1])
        p.stagger = 24
        p.last_step = self.tick
        p.planted = False
        events.append(dict(type="imbalance", seat=i))

    def _drive(self, i):
        p = self.runners[i]
        j = p.dof
        v = self.data.qvel[j : j + 5]
        pos = self.data.qpos
        force = self.data.qfrc_applied
        _, y, z = self.position(i)
        carry = self.drum_speed * z if self.drum and p.grounded else 0.0
        desired = (0.0, 0.0) if p.locked else p.wish
        grip = 24 if p.grounded else 1.9
        if p.dive:
            grip *= 0.25
        if p.stagger:
            grip *= 0.16
        for axis in range(2):
            target = desired[axis] + (carry if axis else 0)
            force[j + axis] = max(-grip, min(grip, (target - v[axis]) * 13)) if p.drive else 0
        for a in (0, 1):
            # A finite ankle torque keeps a stationary character upright but yields to impacts.
            aim = (p.step_vector[1] * -0.12, p.step_vector[0] * 0.12)[a] if p.stagger else 0.0
            if p.dive:
                aim += (-cos(p.heading), sin(p.heading))[a] * min(0.85, p.dive / 12)
            error = aim - pos[p.pos + 3 + a]
            force[j + 3 + a] = max(-13, min(13, error * 24 - v[3 + a] * 3.4))
        for side, (d, q) in enumerate(zip(p.foot_dofs, p.foot_pos)):
            for axis in (0, 1):
                target = p.step_vector[axis] * 0.33 if p.stagger and side == p.step_side else 0.0
                force[d + axis] = max(
                    -30, min(30, (target - pos[q + axis]) * 230 - self.data.qvel[d + axis] * 4)
                )

    def _substep(self):
        mj.mj_step(self.model, self.data)

    def advance(self):
        self.tick += 1
        events = []
        loads = [[{}, {}] for p in self.runners]
        hits = {}
        impact = [0.0 for p in self.runners]
        for sub in range(SUBSTEPS):
            # MuJoCo retains applied forces until the caller replaces them.
            self.data.qfrc_applied.fill(0)
            for i, p in enumerate(self.runners):
                if p.active:
                    self._drive(i)
            for (i, j), rest in list(self.grabs.items()):
                a, b = self.runners[i], self.runners[j]
                if not (a.locked and b.locked and a.active and b.active):
                    del self.grabs[i, j]
                    continue
                displacement = self.data.xpos[b.body] - self.data.xpos[a.body] - rest
                tether = np.clip(
                    95 * displacement + 7 * (self.velocity(j) - self.velocity(i)), -16, 16
                )
                self.data.qfrc_applied[a.dof : a.dof + 3] += tether
                self.data.qfrc_applied[b.dof : b.dof + 3] -= tether
            if self.drum:
                self.data.qvel[0] = -self.drum_speed
            self._substep()
            for c in range(self.data.ncon):
                contact = self.data.contact[c]
                if contact.exclude:
                    continue
                a, b = int(contact.geom1), int(contact.geom2)
                if a in self.shells and b in self.shells:
                    first, last = self.shells[a], self.shells[b]
                    mj.mj_contactForce(self.model, self.data, c, self.force)
                    pair = tuple(sorted((first, last)))
                    hits[pair] = hits.get(pair, 0.0) + max(0.0, self.force[0]) / (HZ * SUBSTEPS)
                    continue
                pad = a if a in self.pads else b
                tile = b if pad == a else a
                if pad not in self.pads or tile not in self.tiles:
                    continue
                nz = float(contact.frame[2]) * (1 if tile == a else -1)
                if nz < 0.40:
                    continue
                i, side = self.pads[pad]
                mj.mj_contactForce(self.model, self.data, c, self.force)
                normal = max(0.0, float(self.force[0])) * nz / SUBSTEPS
                if normal < 0.005:
                    continue
                key = self.tiles[tile]
                feet = loads[i][side]
                feet[key] = feet.get(key, 0.0) + normal
                impact[i] += normal
        # qpos is integrated at the end of mj_step; expose matching world transforms.
        mj.mj_kinematics(self.model, self.data)
        for pair, impulse in hits.items():
            if impulse < 0.12:
                continue
            if self.tick - self.last_hits.get(pair, -100) > 7:
                self.last_hits[pair] = self.tick
                events.append(dict(type="collision", seats=list(pair), impulse=round(impulse, 3)))
            for i in pair:
                p = self.runners[i]
                v = self.velocity(i)
                dx, dy = v[0] - p.wish[0], v[1] - p.wish[1]
                speed = hypot(dx, dy)
                if not p.grounded or p.stagger or speed < 0.8 or impulse < 0.23:
                    continue
                self._reach(i, dx, dy, events)
        for i, p in enumerate(self.runners):
            if not p.active:
                continue
            p.contacts = loads[i]
            p.load = {}
            for foot in p.contacts:
                for key, amount in foot.items():
                    p.load[key] = p.load.get(key, 0.0) + amount
            ground = bool(p.load) and self.tick - p.takeoff > 3
            if ground:
                floor = max(p.load, key=p.load.get)
                if p.air_frames >= 4:
                    events.append(dict(type="land", seat=i, tile=floor, force=round(impact[i], 2)))
                p.last_floor = floor
            p.air_frames = 0 if ground else p.air_frames + 1
            if p.air_frames == 4 and self.tick - p.takeoff > 6:
                events.append(dict(type="unseat", seat=i))
            p.single_frames = (
                p.single_frames + 1 if ground and sum(map(bool, p.contacts)) == 1 else 0
            )
            if p.single_frames >= 3 and not p.stagger and self.tick - p.takeoff > 12:
                side = 0 if p.contacts[0] else 1
                foot = self.data.geom_xpos[p.feet[side]]
                body = self.data.xpos[p.body]
                vx, vy, _ = self.velocity(i)
                dx, dy = body[0] + vx * 0.085 - foot[0], body[1] + vy * 0.085 - foot[1]
                if hypot(dx, dy) > 0.32:
                    self._reach(i, dx, dy, events)
            p.grounded = ground
            if p.stagger:
                p.stagger -= 1
                extension = self.data.qpos[p.foot_pos[p.step_side] : p.foot_pos[p.step_side] + 2]
                reached = float(np.dot(extension, p.step_vector)) > 0.22
                if reached and p.contacts[p.step_side] and not p.planted:
                    p.planted = True
                    events.append(
                        dict(
                            type="plant",
                            seat=i,
                            tile=max(p.contacts[p.step_side], key=p.contacts[p.step_side].get),
                        )
                    )
                if p.stagger == 0:
                    upright = max(abs(self.data.qpos[p.pos + 3 : p.pos + 5])) < 0.5
                    typ = "recover" if p.planted and ground and upright else "miss"
                    events.append(dict(type=typ, seat=i))
            p.locked = max(0, p.locked - 1)
            p.dive = max(0, p.dive - 1)
            vx, vy, _ = self.velocity(i)
            p.stride += hypot(vx, vy) * DT * (4 if ground else 0)
            turn = atan2(sin(p.heading - p.facing), cos(p.heading - p.facing))
            p.facing += max(-0.18, min(0.18, turn))
        return events
