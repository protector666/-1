"""Shared input decoding and geometry for the four house competitors."""
import json
import math
import random
import sys

DIRECTIONS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
CELLS = [(q, r) for q in range(-5, 6) for r in range(-5, 6) if abs(q+r) <= 5]
INDEX = {cell:i for i, cell in enumerate(CELLS)}
NEIGHBORS = [[INDEX[q+dq, r+dr] for dq,dr in DIRECTIONS if (q+dq,r+dr) in INDEX] for q,r in CELLS]


def distance(a, b):
    q,r = a[0]-b[0], a[1]-b[1]
    return max(abs(q), abs(r), abs(q+r))


def region(index, row, blocked):
    seen, stack = {index, blocked}, [index]
    size = 0
    while stack:
        i = stack.pop()
        size += 1
        for n in NEIGHBORS[i]:
            if n not in seen and row[n] >= "2":
                seen.add(n)
                stack.append(n)
    return size


def steer(style, obs, me):
    if me["held"] or me["recovery"]:return {"type":"STAY"}
    layer=max(0,me["layer"])
    terrain=obs["tiles"][layer]
    drum=obs["mode"]=="roller"
    # Unroll the crown of the drum for route selection; the referee resolves contacts in 3-D.
    x=me["x"]
    z=(math.atan2(me["z"],me["y"])-obs["drumAngle"])*11*1.5/(2*math.pi) if drum else me["z"]
    rivals=[p for p in obs["players"] if p["alive"] and p["seat"]!=me["seat"] and p["layer"]==layer]
    can_jump=me["canJump"] and not me["cd"]
    candidates=[]
    for direction in range(6):
        angle=-direction*math.pi/3
        dx,dz=math.cos(angle),math.sin(angle)
        if me["grabEnabled"] and not me["grabCd"] and style=="island_cutter":
            for other in rivals:
                rx,rz=other["x"]-x,other["z"]-me["z"]
                d=math.hypot(rx,rz)
                if .01<d<1.02 and rx*dx+rz*dz>d*.80 and not other["grabCd"]:
                    return {"type":"GRAB","dir":direction}
        for kind,reach in (("MOVE",1.15),("JUMP",2.6),("DIVE",3.3)):
            if kind!="MOVE" and not can_jump:continue
            tx,tz=x+dx*reach,z+dz*reach
            r=round(tz/1.5)
            if drum:r=(r+5)%11-5
            q=round(tx/1.73205-r/2)
            index=INDEX.get((q,r))
            if index is None:continue
            value=int(terrain[index])
            clearance=sum(terrain[j]!="0" for j in NEIGHBORS[index])
            alignment=(dx*me["vx"]+dz*me["vz"])*.24
            score=value*3+clearance*.28+alignment
            if drum:score-=abs(math.sin(obs["drumAngle"]+2*math.pi*r/11+.12))*6
            if kind!="MOVE":score-=1.4 if kind=="JUMP" else 2.4
            bias=math.sin(obs["seed"]+me["seat"]*7+direction*13+obs["tick"]//60)
            if style=="random_walker":score+=bias*1.2
            if style=="space_maximizer":score+=clearance*.5
            if style=="edge_conserver":score+=max(abs(q),abs(r),abs(q+r))*.48
            if style=="island_cutter" and rivals:
                score-=min(5,min(math.hypot(tx-p["x"],me["z"]+dz*reach-p["z"]) for p in rivals))*.45
            candidates.append((score+bias*.03,direction,kind))
    if not candidates:return {"type":"STAY"}
    _,direction,kind=max(candidates)
    return {"type":kind,"dir":direction}


def decide(style, obs):
    me = obs["players"][obs["you"]]
    if obs["protocol"] in (5,6):
        if __package__:
            from .tactics import play
        else:
            from tactics import play
        return play(style, obs)
    if obs["protocol"] in (3,4):return steer(style,obs,me)
    q,r,z = me["q"],me["r"],me["layer"]
    if me.get("recovery"):
        return {"type":"STAY"}
    row = obs["tiles"][z]
    enemies = [(p["q"],p["r"]) for p in obs["players"]
               if p["alive"] and p["seat"] != me["seat"] and p["layer"] == z]
    rng = random.Random((obs["seed"] * 401 + obs["tick"]) * 8 + me["seat"])
    best, move = None, {"type":"STAY"}
    if me.get("grabEnabled") and not me["grabCd"] and style == "island_cutter" and row[INDEX[q,r]] >= "2":
        for direction,(dq,dr) in enumerate(DIRECTIONS):
            if (q+dq,r+dr) in enemies:
                return {"type":"GRAB","dir":direction}
    for steps in range(4 if obs["protocol"] >= 2 else 3):
        if steps >= 2 and me["cd"]:
            continue
        for direction,(dq,dr) in enumerate(DIRECTIONS if steps else [(0,0)]):
            cell = q+dq*steps, r+dr*steps
            drum = obs.get("mode") == "roller"
            if drum:
                wrapped = (cell[1]+5)%11-5
                cell = cell[0]+cell[1]//2-wrapped//2,wrapped
            i = INDEX.get(cell)
            if i is None:
                continue
            landing = z
            while landing >= 0 and obs["tiles"][landing][i] <= "1":
                landing -= 1
            exits = sum(row[n] == "3" for n in NEIGHBORS[i])
            tie = rng.random()
            if style == "random_walker":
                detail = (row[i] == "3", steps == 1, tie)
            elif style == "space_maximizer":
                detail = (region(i,row,INDEX[q,r]), exits, steps == 1, tie)
            elif style == "island_cutter":
                nearest = min((distance(cell, e) for e in enemies), default=4)
                # Occupy a narrow bridge just ahead of a rival while keeping one exit.
                detail = (exits > 0, -abs(nearest-1), -abs(exits-2), row[i] == "3", steps == 1, tie)
            else:
                detail = (steps == 0 and row[i] == "2" and cell not in enemies,
                          distance(cell,(0,0)), exits > 0, steps == 1, tie)
            slope = abs((3*cell[1]+obs["tick"]+1+16)%33-16) if drum else 0
            dive_risk = steps==3 and (row[i]!="3" or cell in enemies)
            score = (slope<=8,landing,not dive_risk,slope<=6,*detail)
            if best is None or score > best:
                best = score
                move = {"type":("STAY","MOVE","JUMP","DIVE")[steps]}
                if steps:
                    move["dir"] = direction
    return move


def run(style):
    print('{"ready":1}', flush=True)
    for line in sys.stdin:
        print(json.dumps(decide(style,json.loads(line))), flush=True)
