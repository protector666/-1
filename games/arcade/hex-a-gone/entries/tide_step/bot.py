"""踏潮步 · EP01-S4 V1"""
import json
import math
import sys


CELLS = [(q, r) for q in range(-5, 6) for r in range(-5, 6) if abs(q+r) <= 5]
POS = [math.sqrt(3)*(q+r/2) + 1.5j*r for q, r in CELLS]
NEAR = [[j for j, b in enumerate(POS) if 0 < abs(a-b) < 1.8] for a in POS]
ROWS = {r: [i for i, cell in enumerate(CELLS) if cell[1] == r] for r in range(-5, 6)}
R = 0.75 / math.sin(math.pi/11)


def action(vec, kind="MOVE"):
    if kind == "MOVE" and abs(vec) < .16:
        return {"type": "STAY"}
    d = round(-math.atan2(vec.imag, vec.real)*3/math.pi) % 6
    return {"type": kind, "dir": d}


def flight(height, vy):
    return (vy + math.sqrt(max(0, vy*vy + 30*height))) / 15


def choose(s):
    me = s["players"][s["you"]]
    if not me["alive"] or me["held"]:
        return {"type": "STAY"}
    p = complex(me["x"], me["z"])
    v = complex(me["vx"], me["vz"])
    y, vy = me["y"], me["vy"]
    tick, mode = s["tick"], s["mode"]
    roll = mode == "roller"
    ground = me["grounded"]
    ready = me["canJump"] and not (me["cd"] or me["recovery"])
    feet = [i for i in me["support"] if i >= 0]
    level = 0 if roll else (max(feet)//91 if feet else max(0, min(2, round(y/3.1))))
    ice = mode == "ice" and level == 1
    tiles = "".join(s["tiles"])
    ttl = [9999 if a != "0" else 0 for a in tiles]
    for key, end in s["expires"].items():
        i = int(key)
        if ttl[i]:
            ttl[i] = max(0, end-tick)
    for key, hp in s["iceRemaining"].items():
        i = int(key)
        if ttl[i]:
            ttl[i] = 4*hp
    left = max((ttl[i] for i in feet), default=s["brickLifetime"])
    foes = [(complex(b["x"], b["z"]), complex(b["vx"], b["vz"]), b["y"])
            for n, b in enumerate(s["players"]) if n != s["you"] and b["alive"]]
    radius = 2.05 if mode == "grab" else 1.48
    danger = any(abs(h-y) < 1.5 and min(abs(a-p), abs(a-p+.28*(u-v))) < radius
                 for a, u, h in foes)

    def plan(layer, t, walk=False, dive=False, launch=False):
        # 预测落点和落地后制动距离，分别估算惯性与可控位移。
        if launch:
            drift, reach = .19, 3.10
        elif walk:
            drift, reach = .11, 3.55*(t-.11)
        else:
            drag = math.exp(-1.75*t)
            drift = (1-drag)/1.75 + .105*drag
            reach = 3.55*(t+.105-drift)
        if dive:
            reach += 2.8*drift
        center = p + drift*v
        if roll and walk:
            center += 1j*(t-drift)*s["drumSpeed"]*high
        base = 91*layer
        thin = mode == "ice" and layer == 1
        rivals = [(a, a+u*min(.52, t)) for a, u, h in foes
                  if roll or abs(h-3.1*layer) < 1.95]
        safe = [ttl[base+i] > 60*t+36 for i in range(91)]
        room = [sum(safe[j] for j in adj) for adj in NEAR]
        best, aim = -math.inf, -p
        for i, dest in enumerate(POS):
            life = ttl[base+i]-60*t
            if life <= 2 or ((walk or launch) and not roll and base+i in feet):
                continue
            score = 0
            if roll:
                w = s["drumSpeed"]
                row = CELLS[i][1]
                angle = s["drumAngle"] + 2*math.pi*row/11 + w*t
                if math.cos(angle) < .58:
                    continue
                z = R*math.sin(angle)
                score -= 2.5*(z + 1.55*w)**2 + .043*dest.real**2
                # 包括滚筒首尾两排交接处，检查即将转上来的下一排。
                incoming = row - (1 if w > 0 else -1)
                next_row = (incoming+5) % 11 - 5
                if not any(ttl[j] > 60*t+130 and abs(POS[j].real-dest.real) < 1
                           for j in ROWS[next_row]):
                    score -= 2.6
                dest = complex(dest.real, .80*z)
            if abs(dest-center) > reach+1.65:
                continue
            exits = [j for j in NEAR[i] if safe[j]]
            score += .39*room[i] + .10*sum(room[j] for j in exits)
            if not exits:
                score -= 1.7
            if not roll:
                score -= .013*abs(dest)**2
                if layer and s["tiles"][layer-1][i] == "0":
                    score -= .8
                if thin and not walk and not launch and exits:
                    # 落冰时偏向有完整邻砖的一侧。
                    j = max(exits, key=lambda j: room[j]-abs(POS[j]-center))
                    dest += .38*(POS[j]-dest)
            if life < 60:
                score -= (60-life)*(.065 if roll else .12)
            for a, b in rivals:
                dist = min(abs(dest-a)+.55*t, abs(dest-b))
                score -= 1.15*max(0, 3.4-dist) + 5*max(0, radius-dist)
            delta = dest-center
            cost = abs(delta)
            miss = max(0, cost-reach)
            if miss > .91 and not roll:
                continue
            score -= 2.1*cost + 7*miss + 20*miss**2
            if score > best:
                best, aim = score, delta
        return best, aim

    if roll:
        high = math.sqrt(max(0, R*R-p.imag**2))
        if not ground:
            t = max(.04, flight(y-high, vy))
            return action(plan(0, t)[1])
        score, aim = plan(0, .52, walk=True)
        if ready and (left <= 22 or score < -5 or abs(me["slope"]) > .63):
            t = max(.35, flight(y-R, 6+vy))
            value, jump = plan(0, t)
            if value > score-2:
                return action(jump, "JUMP")
        if abs(aim) < .38 and not danger and abs(me["slope"]) < .43:
            return {"type": "STAY"}
        return action(aim)

    if not ground:
        # 从上往下检查拦截面，已经穿过或够不到的层直接略过。
        for layer in (2, 1, 0):
            dh = y-3.1*layer
            if dh < -.13 and (vy <= 0 or vy*vy + 30*dh < 0):
                continue
            t = max(.03, flight(dh, vy))
            score, aim = plan(layer, t)
            if score > -math.inf or layer == 0:
                return action(aim)
        return action(-p-.2*v)

    if not ice and not danger:
        if not feet and tick < 12:
            return {"type": "STAY"}
        # 临近封顶且周围宽裕时争取多踩新砖。
        if tick > 1560:
            run, step = plan(level, .57, walk=True)
            if run > -.4:
                return action(step)
        # 分踩新旧砖时，先向还能站稳两个决策周期的那一侧收步。
        anchors = [POS[i%91]-p-.105*v for i in feet if ttl[i] > 26]
        if anchors:
            offset = min(anchors, key=abs)
            if abs(offset) < .79:
                return {"type": "STAY"}
            if abs(offset) < 1.16:
                return action(offset)
        if ready and left > 14 and abs(v) < 1.65:
            value, step = plan(level, 1., launch=True)
            if value > -math.inf:
                return action(step)
    run, step = plan(level, .57, walk=True)
    if not ready or (ice and run > -6 and not danger):
        return action(step)
    t = max(.4, flight(y-3.1*level, 6+vy))
    score, jump = plan(level, t)
    if score < -4:
        value, dive = plan(level, .52, dive=True)
        if value > score+2.4 and (value > -12 or score == -math.inf):
            return action(dive, "DIVE")
        if run > score+2 and run > -7:
            return action(step)
        if score == -math.inf and level:
            t = flight(y-3.1*(level-1), 6+vy)
            jump = plan(level-1, t)[1]
    return action(jump, "JUMP")


if __name__ == "__main__":
    print('{"ready":1}', flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(json.loads(line))), flush=True)
