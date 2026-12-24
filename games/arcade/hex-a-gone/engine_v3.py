"""EP01 v3. The referee owns the physical clock, contacts and Bot input latches."""

from collections import Counter
from math import atan2, cos, fsum, hypot, pi, sin
from random import Random

from . import engine_v1, engine_v2
from .engine_v1 import CELLS, DIRECTIONS, INDEX, ring
from .physics import DT, G, HEIGHT, HZ, ROOT3, World, planar, tile_pose

MODES = engine_v2.MODES
PERIOD = 12
MAX_TICKS = 30 * HZ
STRIDE_SPEED = 3.55
CELL_COUNT = len(CELLS)
MOVE_DIR = tuple((cos(-i * pi / 3), sin(-i * pi / 3)) for i in range(6))


def validate(action, player):
    if not isinstance(action, dict):
        return False
    if action == {"type": "STAY"}:
        return True
    if (
        set(action) != {"type", "dir"}
        or type(action["dir"]) is not int
        or not 0 <= action["dir"] < 6
    ):
        return False
    kind = action["type"]
    if kind == "MOVE":
        return True
    if kind in ("JUMP", "DIVE"):
        return player["canJump"] and not (player["cd"] or player["recovery"] or player["held"])
    return kind == "GRAB" and player["grabEnabled"] and not (player["grabCd"] or player["held"])


def nearest(x, s):
    r = s / 1.5
    q = x / ROOT3 - r / 2
    a, b, c = round(q), round(r), round(-q - r)
    if abs(a - q) > abs(b - r) and abs(a - q) > abs(c + q + r):
        a = -b - c
    elif abs(b - r) > abs(c + q + r):
        b = -a - c
    return a, b


def pose(world, seat):
    runner = world.runners[seat]
    x, z, y = world.position(seat)
    vx, vz, vy = world.velocity(seat)
    tilt = world.data.qpos[runner.pos + 3 : runner.pos + 5]
    feet = []
    for id in runner.feet:
        fx, fz, fy = world.data.geom_xpos[id]
        feet.append([round(float(a), 4) for a in (fx, fy - 0.09, fz)])
    return dict(
        x=round(x, 4),
        y=round(y, 4),
        z=round(z, 4),
        vx=round(float(vx), 4),
        vy=round(float(vy), 4),
        vz=round(float(vz), 4),
        lean=[round(float(n), 4) for n in tilt],
        yaw=round(runner.facing, 4),
        stride=round(runner.stride, 4),
        feet=feet,
        support=[max(f, key=f.get) if f else -1 for f in runner.contacts],
        grounded=runner.grounded,
        stagger=runner.stagger,
        prone=runner.dive,
        held=runner.locked,
    )


class Engine:
    world_type = World
    sample_pose = staticmethod(pose)
    protocol = 3
    brick_lifetime = 58
    ice_step = 10

    def __init__(self, seed, lineup, mode="classic"):
        if not 4 <= len(lineup) <= 8 or mode not in MODES:
            raise ValueError("检查席位数和赛制")
        self.seed, self.mode, self.tick = seed, mode, 0
        self.drum = mode == "roller"
        tiles = {}
        self.board = [[0] * CELL_COUNT for _ in range(3)]
        for layer in [0] if self.drum else [0, 1, 2]:
            for n, (q, r) in enumerate(CELLS):
                if mode == "bridge" and layer == 2 and abs(2 * q + r) <= 2 and r != 0:
                    continue
                tiles[layer * CELL_COUNT + n] = (layer, q, r)
                self.board[layer][n] = 3
        layer = 0 if self.drum else 2
        outer = [qr for qr in ring() if self.board[layer][INDEX[qr]]]
        if self.drum:
            outer = [(-4, -1), (-2, -1), (0, -1), (2, -1), (4, 1), (2, 1), (0, 1), (-2, 1)]
        starts = []
        self.players = []
        self.tie = list(range(len(lineup)))
        Random(seed).shuffle(self.tie)
        self.phases = [n * PERIOD // len(lineup) for n in self.tie]
        for i, bot in enumerate(lineup):
            q, r = outer[(seed + i * len(outer) // len(lineup)) % len(outer)]
            x, z, y, _ = tile_pose(layer, q, r, self.drum)
            starts.append((x, z, y + 0.008))
            self.players.append(
                dict(
                    seat=i,
                    bot=bot,
                    q=q,
                    r=r,
                    layer=layer,
                    alive=True,
                    out=None,
                    reason=None,
                    cd=0,
                    grabCd=0,
                    recovery=0,
                    grabEnabled=mode == "grab",
                    phase=self.phases[i],
                )
            )
        self.world = self.world_type(tiles, starts, self.drum)
        self.visits = [set() for _ in lineup]
        self.cracks = {}
        self.wear = Counter()
        self._snapshot()

    @property
    def done(self):
        return self.tick >= MAX_TICKS or sum(p["alive"] for p in self.players) <= 1

    def _snapshot(self):
        for p in self.players:
            if not p["alive"]:
                continue
            i = p["seat"]
            p.update(self.sample_pose(self.world, i))
            contacts = self.world.runners[i].load
            p["canJump"] = p["grounded"] and any(
                self.cracks.get(k, self.tick + 2) > self.tick + 1 for k in contacts
            )
            if self.drum:
                theta = atan2(p["z"], p["y"]) - self.drum_angle
                row = round(theta * 11 / (2 * pi))
                r = (row + 5) % 11 - 5
                q = round(p["x"] / ROOT3 - r * 0.5)
                p["q"], p["r"] = q, r
            else:
                p["q"], p["r"] = nearest(p["x"], p["z"])
        self._frame = {
            "tick": self.tick,
            "mode": self.mode,
            "stepHz": HZ,
            "drumAngle": round(self.drum_angle, 7),
            "players": [p.copy() for p in self.players],
            "tiles": ["".join(map(str, row)) for row in self.board],
        }

    @property
    def drum_angle(self):
        return -float(self.world.data.qpos[0]) if self.drum else 0.0

    def frame(self):
        return self._frame

    def decision_seats(self):
        return [p["seat"] for p in self.players if p["alive"] and p["phase"] == self.tick % PERIOD]

    def observation(self):
        return {
            "protocol": self.protocol,
            "seed": self.seed,
            "period": PERIOD,
            "expires": dict(self.cracks),
            **self.frame(),
        }

    def _out(self, p, reason, events):
        p.update(alive=False, out=self.tick, reason=reason, layer=-1, grounded=False)
        i = p["seat"]
        runner = self.world.runners[i]
        runner.active = False
        for gid in [*runner.feet, self.world.model.geom(f"shell{i}").id]:
            self.world.model.geom_contype[gid] = self.world.model.geom_conaffinity[gid] = 0
        events.append(dict(type="out", seat=i, reason=reason))

    def _control(self, p, action, events):
        seat = p["seat"]
        runner = self.world.runners[seat]
        kind = action["type"]
        if kind == "STAY":
            runner.wish = (0.0, 0.0)
            return
        dx, dz = MOVE_DIR[action["dir"]]
        runner.heading = atan2(dx, dz)
        if kind == "GRAB":
            p["grabCd"] = 36
            choices = []
            for other in self.players:
                if not other["alive"] or other["seat"] == seat or other["grabCd"]:
                    continue
                x, z = other["x"] - p["x"], other["z"] - p["z"]
                dist = hypot(x, z)
                if (
                    abs(other["y"] - p["y"]) < 0.75
                    and dist < 1.12
                    and dx * x + dz * z > dist * 0.38
                ):
                    choices.append((dist, self.tie[other["seat"]], other["seat"]))
            if choices:
                target = min(choices)[2]
                self.players[target]["grabCd"] = 36
                self.world.hold(seat, target)
                events.append(dict(type="grab", seat=seat, target=target))
            return
        runner.wish = (dx * STRIDE_SPEED, dz * STRIDE_SPEED)
        if kind in ("DIVE", "JUMP") and self.world.jump(seat, kind == "DIVE"):
            p["cd"] = 54
            events.append(dict(type=kind.lower(), seat=seat))

    def _remove(self, key):
        layer, n = divmod(key, CELL_COUNT)
        self.board[layer][n] = 0
        self.world.remove(key)
        for r in self.world.runners:
            if key not in r.load:
                continue
            del r.load[key]
            for foot in r.contacts:
                foot.pop(key, None)
            r.grounded = bool(r.load) and r.grounded
            if r.load:
                r.last_floor = max(r.load, key=r.load.get)

    def _tiles(self, events):
        loads = {}
        for i, r in enumerate(self.world.runners):
            if not r.active:
                continue
            for k, force in r.load.items():
                loads.setdefault(k, []).append(force)
            self.visits[i].update(r.load)
        for key in sorted(loads):
            force = fsum(loads[key])
            if key in self.world.disabled:
                continue
            layer, n = divmod(key, CELL_COUNT)
            if self.mode == "ice" and layer == 1:
                # Force integrated over time; hard landings contribute an extra brittle impulse.
                self.wear[key] += (force + 2.2 * max(0, force - 27)) * DT
                value = max(0, 3 - int(self.wear[key] / self.ice_step))
                if value != self.board[layer][n]:
                    self.board[layer][n] = value
                    events.append(dict(type="ice", index=n, layer=layer, left=value))
                    if not value:
                        self._remove(key)
            elif key not in self.cracks:
                self.cracks[key] = self.tick + self.brick_lifetime
        for key, end in list(self.cracks.items()):
            layer, n = divmod(key, CELL_COUNT)
            self.board[layer][n] = 2 if end - self.tick > 26 else 1

    def step(self, actions, faults=None):
        if self.done:
            raise ValueError("比赛已结束")
        due = self.decision_seats()
        if set(actions) - set(due):
            raise ValueError("席位尚未到决策时刻")
        self.tick += 1
        events = []
        for key, end in list(self.cracks.items()):
            if end == self.tick:
                self._remove(key)
                del self.cracks[key]
                events.append(dict(type="break", tile=key))
        for seat in due:
            p = self.players[seat]
            action = actions.get(seat, {"type": "STAY"})
            fault = (faults or {}).get(seat)
            if not validate(action, p):
                fault = fault or "invalid_action"
            if fault:
                events.append(dict(type="fault", seat=seat, reason=fault))
                action = {"type": "STAY"}
                if fault == "timeout_limit":
                    self._out(p, fault, events)
                    continue
            self._control(p, action, events)
        events.extend(self.world.advance())
        self._tiles(events)
        for p in self.players:
            if not p["alive"]:
                continue
            i = p["seat"]
            r = self.world.runners[i]
            p["cd"] = max(0, p["cd"] - 1)
            p["grabCd"] = max(0, p["grabCd"] - 1)
            p["recovery"] = r.dive if r.grounded else 0
            if r.grounded and r.last_floor >= 0:
                layer = r.last_floor // CELL_COUNT
                if layer < p["layer"]:
                    events.append({"type": "fall", "seat": i, "from": p["layer"], "to": layer})
                p["layer"] = layer
            if self.world.position(i)[2] < (-4.3 if self.drum else -2.2):
                p.update(self.sample_pose(self.world, i))
                events.append({"type": "fall", "seat": i, "from": p["layer"], "to": -1})
                self._out(p, "rotation" if self.drum else "void", events)
        self._snapshot()
        return events

    def standings(self):
        def key(p):
            return (
                p["alive"],
                self.tick if p["alive"] else p["out"],
                p["layer"],
                len(self.visits[p["seat"]]),
                self.tie[p["seat"]],
            )

        return [
            dict(
                seat=p["seat"],
                bot=p["bot"],
                rank=n + 1,
                out=p["out"],
                reason=p["reason"] or ("tick_limit" if self.tick >= MAX_TICKS else "survived"),
                tiles=len(self.visits[p["seat"]]),
            )
            for n, p in enumerate(sorted(self.players, key=key, reverse=True))
        ]


def highlights(frames):
    tags = {
        "collision": "身体碰撞",
        "imbalance": "边缘失衡",
        "recover": "救步成功",
        "miss": "救步踩空",
        "fall": "穿层坠落",
        "dive": "飞扑抢砖",
        "grab": "短抓争砖",
        "jump": "起跳",
        "out": "淘汰",
    }
    marks = []
    last = {}
    for f in frames:
        for e in f["events"]:
            tag = tags.get(e["type"])
            if e["type"] == "ice" and e["left"] == 0:
                tag = "薄冰破裂"
            if tag and f["tick"] - last.get(tag, -HZ) >= HZ:
                marks.append(dict(tick=f["tick"], tag=tag))
                last[tag] = f["tick"]
    return marks + [dict(tick=frames[-1]["tick"], tag="终局定格")]


def replay_engine(record):
    if record["version"] == "3.0.0":
        return Engine(record["seed"], record["seats"], record["mode"])
    return engine_v2.replay_engine(record)
