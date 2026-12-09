"""Hex-a-Gone v1. Integer board, simultaneous decisions, ordered settlement."""
from collections import defaultdict
import random

from .highlights import highlights

RADIUS = 5
DIRECTIONS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
CELLS = [(q, r) for q in range(-RADIUS, RADIUS + 1) for r in range(-RADIUS, RADIUS + 1)
         if abs(q + r) <= RADIUS]
INDEX = {cell: i for i, cell in enumerate(CELLS)}
INTACT = 3
MAX_TICKS = 400


def ring():
    q, r = -RADIUS, RADIUS
    points = []
    for dq, dr in DIRECTIONS:
        for _ in range(RADIUS):
            points.append((q, r))
            q, r = q + dq, r + dr
    return points


def validate(action, player):
    if not isinstance(action, dict):
        return False
    if action.get("type") == "STAY":
        return set(action) == {"type"}
    return (set(action) == {"type", "dir"} and action["type"] in ("MOVE", "JUMP")
            and type(action["dir"]) is int and 0 <= action["dir"] < 6
            and (action["type"] != "JUMP" or player["cd"] == 0))


class Engine:
    def __init__(self, seed, lineup):
        if not 4 <= len(lineup) <= 8:
            raise ValueError("需要 4 至 8 个席位")
        self.seed = seed
        self.tick = 0
        self.board = [[INTACT] * len(CELLS) for _ in range(3)]
        self.players = []
        self.visits = [set() for _ in lineup]
        self.tie = list(range(len(lineup)))
        random.Random(seed).shuffle(self.tie)
        outer = ring()
        for i, bot in enumerate(lineup):
            q, r = outer[(seed + i * len(outer) // len(lineup)) % len(outer)]
            self.players.append(dict(seat=i, bot=bot, q=q, r=r, layer=2, cd=0, alive=True,
                                     out=None, reason=None))

    @property
    def done(self):
        return self.tick >= MAX_TICKS or sum(p["alive"] for p in self.players) <= 1

    def frame(self):
        return {"tick":self.tick, "tiles":["".join(map(str, row)) for row in self.board],
                "players":[p.copy() for p in self.players]}

    def observation(self):
        return {"protocol":1, "seed":self.seed, **self.frame()}

    def visit(self, p):
        key = (p["q"], p["r"])
        if key in INDEX and self.board[p["layer"]][INDEX[key]]:
            self.visits[p["seat"]].add((p["layer"], key))
            row = self.board[p["layer"]]
            if row[INDEX[key]] == INTACT:
                row[INDEX[key]] = 2

    def eliminate(self, p, reason, events):
        p.update(alive=False, out=self.tick, reason=reason)
        events.append({"type":"out", "seat":p["seat"], "reason":reason})

    def step(self, actions, faults=None):
        if self.done:
            raise ValueError("比赛已结束")
        faults = faults or {}
        self.tick += 1
        events = []
        for row in self.board:
            row[:] = [v - 1 if v in (1, 2) else v for v in row]
        live = [p for p in self.players if p["alive"]]
        before = {p["seat"]:p["layer"] for p in live}
        for p in live:
            seat = p["seat"]
            self.visit(p)
            if seat in faults:
                events.append({"type":"fault", "seat":seat, "reason":faults[seat]})
            if faults.get(seat) == "timeout_limit":
                self.eliminate(p, "timeout_limit", events)
                continue
            action = actions.get(seat, {"type":"STAY"})
            valid = validate(action, p)
            if not valid:
                events.append({"type":"fault", "seat":seat, "reason":"invalid_action"})
            kind = action["type"] if valid else "STAY"
            p["cd"] = max(0, p["cd"] - 1)
            if kind != "STAY":
                dq, dr = DIRECTIONS[action["dir"]]
                distance = 1
                if kind == "JUMP":
                    p["cd"] = 4
                    middle = INDEX.get((p["q"] + dq, p["r"] + dr))
                    distance = 2
                    events.append({"type":"jump","seat":seat,
                                   "gap":middle is not None and self.board[p["layer"]][middle] == 0})
                p["q"] += distance * dq
                p["r"] += distance * dr
            if (p["q"], p["r"]) not in INDEX:
                p["layer"] = -1
                self.eliminate(p, "boundary", events)

        for layer in (2, 1, 0):
            groups = defaultdict(list)
            for p in live:
                if p["alive"] and p["layer"] == layer:
                    groups[INDEX[p["q"], p["r"]]].append(p)
            for index, group in groups.items():
                for p in group:
                    self.visit(p)
                row = self.board[layer]
                if len(group) > 1 and row[index]:
                    row[index] -= 1
                    events.append({"type":"collision", "seats":[p["seat"] for p in group]})
                if row[index] == 0:
                    for p in group:
                        p["layer"] -= 1
                        if p["layer"] < 0:
                            self.eliminate(p, "void", events)
        for p in live:
            old = before[p["seat"]]
            if old > p["layer"]:
                events.append({"type":"fall","seat":p["seat"],"from":old,"to":p["layer"]})
        return events

    def area(self, p):
        row = self.board[p["layer"]]
        start = p["q"], p["r"]
        stack, seen = [start], {start}
        while stack:
            q, r = stack.pop()
            for dq, dr in DIRECTIONS:
                cell = q+dq, r+dr
                if cell in INDEX and cell not in seen and row[INDEX[cell]]:
                    seen.add(cell)
                    stack.append(cell)
        return len(seen)

    def standings(self):
        def key(p):
            return (p["alive"], self.tick if p["alive"] else p["out"],
                    p["layer"] if p["alive"] else -1, self.area(p) if p["alive"] else 0,
                    len(self.visits[p["seat"]]), self.tie[p["seat"]])
        return [dict(seat=p["seat"], bot=p["bot"], rank=i+1, out=p["out"],
                     reason=p["reason"] or ("survived" if self.tick < MAX_TICKS else "tick_limit"),
                     tiles=len(self.visits[p["seat"]]))
                for i,p in enumerate(sorted(self.players, key=key, reverse=True))]
