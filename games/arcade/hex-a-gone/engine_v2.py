"""EP01 rules v2. Legacy archives keep their original referee in engine_v1."""
from collections import defaultdict

from . import engine_v1
from .engine_v1 import CELLS, INDEX, DIRECTIONS, INTACT, MAX_TICKS, RADIUS, ring
from .highlights import highlights

MODES = ("classic", "bridge", "grab", "ice", "roller")


def roller_position(q, r):
    """Wrap around the drum while keeping the same offset-column lane."""
    row = (r + 5) % 11 - 5
    return q + r // 2 - row // 2, row


def on_drum(r, tick):
    return abs((3 * r + tick + 16) % 33 - 16) <= 8


def validate(action, player):
    if not isinstance(action, dict):
        return False
    if action == {"type": "STAY"}:
        return True
    if (set(action) != {"type", "dir"} or type(action["dir"]) is not int
            or not 0 <= action["dir"] < 6 or player.get("recovery", 0)):
        return False
    kind = action["type"]
    return (kind == "MOVE" or kind in ("JUMP", "DIVE") and player["cd"] == 0
            or kind == "GRAB" and player.get("grabEnabled") and not player["grabCd"])


class Engine(engine_v1.Engine):
    def __init__(self, seed, lineup, mode="classic"):
        super().__init__(seed, lineup)
        if mode not in MODES:
            raise ValueError(f"未知赛制 {mode}")
        self.mode = mode
        if mode == "bridge":
            for i, (q, r) in enumerate(CELLS):
                if abs(2*q+r) <= 2 and r != 0:
                    self.board[2][i] = 0
        outer = [cell for cell in ring() if self.board[2][INDEX[cell]]]
        if mode == "roller":
            self.board[1:] = [[0]*len(CELLS) for _ in range(2)]
            outer = [(-4,-1),(-2,-1),(0,-1),(2,-1),(4,1),(2,1),(0,1),(-2,1)]
        for i, p in enumerate(self.players):
            q,r = outer[(seed + i * len(outer)//len(lineup)) % len(outer)]
            p.update(q=q,r=r,layer=0 if mode=="roller" else 2,recovery=0,
                     grabEnabled=mode=="grab",grabCd=0)

    def frame(self):
        return {**super().frame(), "mode":self.mode}

    def observation(self):
        return {"protocol":2,"seed":self.seed,**self.frame()}

    def area(self,p):
        if self.mode!="roller":
            return super().area(p)
        start=(p["q"],p["r"])
        seen,stack={start},[start]
        while stack:
            q,r=stack.pop()
            for dq,dr in DIRECTIONS:
                cell=roller_position(q+dq,r+dr)
                if (cell in INDEX and cell not in seen and self.board[0][INDEX[cell]]
                        and on_drum(cell[1],self.tick)):
                    seen.add(cell)
                    stack.append(cell)
        return len(seen)

    def grab_pairs(self, live, actions, events):
        held = set()
        requests = []
        for p in live:
            action = actions[p["seat"]]
            if action["type"] == "GRAB":
                dq,dr = DIRECTIONS[action["dir"]]
                for other in live:
                    if (other["layer"] == p["layer"] and not other["grabCd"]
                            and (other["q"],other["r"]) == (p["q"]+dq,p["r"]+dr)):
                        requests.append((self.tie[p["seat"]], self.tie[other["seat"]], p, other))
        for _,__,p,target in sorted(requests, key=lambda item:item[:2]):
            a,b = p["seat"],target["seat"]
            if a not in held and b not in held:
                held.update((a,b))
                events.append({"type":"grab","seat":a,"target":b})
        return held

    def step(self, actions, faults=None):
        if self.done:
            raise ValueError("比赛已结束")
        self.tick += 1
        faults = dict(faults or {})
        events = []
        live = [p for p in self.players if p["alive"]]
        before = {p["seat"]:p["layer"] for p in live}
        chosen = {}
        for p in live:
            seat = p["seat"]
            action = actions.get(seat, {"type":"STAY"})
            if not validate(action,p):
                faults.setdefault(seat,"invalid_action")
            chosen[seat] = {"type":"STAY"} if seat in faults else action
            if seat in faults:
                events.append({"type":"fault","seat":seat,"reason":faults[seat]})
            if faults.get(seat) == "timeout_limit":
                self.eliminate(p,"timeout_limit",events)
        live = [p for p in live if p["alive"]]
        held = self.grab_pairs(live, chosen, events) if self.mode=="grab" else set()
        for layer,row in enumerate(self.board):
            if self.mode!="ice" or layer!=1:
                row[:] = [v-1 if v in (1,2) else v for v in row]
        for p in live:
            seat = p["seat"]
            if self.mode != "ice" or p["layer"] != 1:
                self.visit(p)
            action = chosen[seat]
            kind = action["type"] if seat not in held else "STAY"
            p["cd"] = max(0,p["cd"]-1)
            p["recovery"] = max(0,p["recovery"]-1)
            p["grabCd"] = 2 if seat in held or action["type"]=="GRAB" else max(0,p["grabCd"]-1)
            if kind in ("MOVE","JUMP","DIVE"):
                dq,dr = DIRECTIONS[action["dir"]]
                distance = {"MOVE":1,"JUMP":2,"DIVE":3}[kind]
                if distance>1:
                    p["cd"] = 4
                    p["recovery"] = int(kind=="DIVE")
                    crossed = [(p["q"]+i*dq,p["r"]+i*dr) for i in range(1,distance)]
                    if self.mode=="roller":
                        crossed = [roller_position(*c) for c in crossed]
                    gap = any(c not in INDEX or self.board[p["layer"]][INDEX[c]]==0 for c in crossed)
                    events.append({"type":"dive" if kind=="DIVE" else "jump","seat":seat,"gap":gap})
                p["q"] += distance*dq
                p["r"] += distance*dr
                if self.mode=="roller":
                    p["q"],p["r"] = roller_position(p["q"],p["r"])
            if (p["q"],p["r"]) not in INDEX:
                p["layer"] = -1
                self.eliminate(p,"boundary",events)
            elif self.mode=="roller" and not on_drum(p["r"],self.tick):
                p["layer"] = -1
                self.eliminate(p,"rotation",events)

        for layer in (2,1,0):
            groups = defaultdict(list)
            for p in live:
                if p["alive"] and p["layer"]==layer:
                    groups[INDEX[p["q"],p["r"]]].append(p)
            for index,group in groups.items():
                row = self.board[layer]
                if self.mode=="ice" and layer==1:
                    if row[index]:
                        for p in group:
                            self.visits[p["seat"]].add((layer,CELLS[index]))
                        row[index] = max(0,row[index]-len(group))
                        events.append({"type":"ice","layer":layer,"index":index,"left":row[index]})
                else:
                    for p in group:
                        self.visit(p)
                    if len(group)>1 and row[index]:
                        row[index]-=1
                        events.append({"type":"collision","seats":[p["seat"] for p in group]})
                if not row[index]:
                    for p in group:
                        p["layer"]-=1
                        if p["layer"]<0:
                            self.eliminate(p,"void",events)
        for p in live:
            old = before[p["seat"]]
            if old>p["layer"]:
                events.append({"type":"fall","seat":p["seat"],"from":old,"to":p["layer"]})
        return events


def replay_engine(record):
    if record["version"] == "1.0.0":
        return engine_v1.Engine(record["seed"], record["seats"])
    if record["version"] == "2.0.0":
        return Engine(record["seed"],record["seats"],record["mode"])
    raise ValueError(f"未知规则版本 {record['version']}")
