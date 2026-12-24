"""踏潮步 · 接力 · EP01-S4 V4"""
import json
import math
import sys


CELLS = [(q, r) for q in range(-5, 6) for r in range(-5, 6) if abs(q+r) <= 5]
POS = [math.sqrt(3)*(q+r/2) + 1.5j*r for q, r in CELLS]
NEAR = [[j for j, b in enumerate(POS) if 0 < abs(a-b) < 1.8] for a in POS]
DIR = [complex(math.cos(d*math.pi/3), -math.sin(d*math.pi/3)) for d in range(6)]
MOVES = DIR + [0j]
R = 0.75 / math.sin(math.pi/11)


def direction(vec):
    return round(-math.atan2(vec.imag, vec.real)*3/math.pi) % 6


def action(vec, kind="MOVE"):
    if kind == "MOVE" and abs(vec) < .16:
        return {"type": "STAY"}
    return {"type": kind, "dir": direction(vec)}


def flight(height, vy):
    return (vy + math.sqrt(max(0, vy*vy + 30*height))) / 15


def air(t):
    drag = math.exp(-1.75*t)
    drift = (1-drag)/1.75 + .105*drag
    return drift, 3.55*(t+.105-drift)


def edge(q):
    return max(abs(q.imag), .8660254*abs(q.real)+.5*abs(q.imag))


def rim_save(p, v, level, ttl, health, ice, ground, ready, left, shaky):
    rim = edge(p)
    if rim < 6.4:
        return None
    soon, coast = edge(p+.24*v), edge(p+.64*v)
    outward = coast > max(7.86, rim+.19)
    if not outward and not (rim > 7.84 and soon > 7.57):
        return None

    inside = [d for d in DIR if edge(p+d) < rim]
    pads = [a for i, a in enumerate(POS) if abs(a-p) < 4.6
            and ttl[91*level+i] > 38 and (not ice or health[i] > 5)]
    below = [a for i, a in enumerate(POS) if level and abs(a-p) < 5
             and ttl[91*(level-1)+i] > 65]

    def cost(d, dive):
        q = p+.46*(v+2.8*d) if dive else p+.22*v+1.15*d
        gap = min((abs(a-q) for a in pads), default=2)
        backup = min((abs(a-q) for a in below), default=2)
        return (edge(q) + 3*max(0, edge(q)-7.45) + .25*gap + .08*backup
                + 2*max(0, gap-.55)**2 + .65*max(0, backup-.7)**2)

    urgent = outward and (soon > 8.15 or left <= 14 or ice or shaky)
    if ground and ready and (urgent or (shaky and rim > 8 and soon > rim-.1)):
        return action(min(inside, key=lambda d: cost(d, True)), "DIVE")
    if not ground or left > 13 or not ready or outward:
        return action(min(inside, key=lambda d: cost(d, False)))
    return None


def roller(s, me, p, v, ttl, foes, ready, left):
    w = s["drumSpeed"]
    z, vz = p.imag, v.imag
    wind = 1j*(R*w + .35*z)
    lead = z + .27*vz + .64*w + .20*me["slope"]
    uphill = abs(lead) > .54
    moves = [d for d in DIR if d.imag*lead < -.35] if uphill else MOVES

    def surface(t):
        pts = []
        for i, a in enumerate(POS):
            if ttl[i] <= 60*t+4 or abs(a.real-p.real) > 4.8:
                continue
            theta = s["drumAngle"] + 2*math.pi*CELLS[i][1]/11 + t*w
            if math.cos(theta) > .51:
                pts.append(complex(a.real, R*math.sin(theta)))
        return pts

    def risk(q, pts, t):
        dist = min((abs(a-q) for a in pts), default=4)
        cost = 12*max(0, dist-.67)**2 + .23*dist
        cost += 3.4*(q.imag+.68*w)**2 + .033*q.real**2
        for a, u, h in foes:
            if h > 1:
                cost += 3.8*max(0, 1.23-abs(q-a-t*u))**2
        return cost

    def steer(t):
        pts = surface(t)
        center = p + min(.50, t+.1)*v
        def loss(q):
            return abs(q-center)**2 + .5*risk(q, pts, t)
        dest = min(pts, key=loss, default=0j)
        aim = complex(dest.real, .70*dest.imag)-center
        if uphill:
            return min(moves, key=lambda d: abs(d-aim))
        return aim

    if not me["grounded"]:
        high = math.sqrt(max(0, R*R-z*z))
        return action(steer(max(.06, flight(me["y"]-high, me["vy"]))))

    # 在侧坡尚未加速下滑时就争取回到筒顶。
    if ready and abs(lead) > 1 and abs(z) > .76 and (
            z*vz > .28 or (abs(z) > 1.14 and z*vz > -.42)):
        near, far = surface(.32), surface(.56)
        def catch(d):
            u = v + 2.8*d
            return risk(p+.32*u, near, .32) + risk(p+.56*u, far, .56)
        return action(min(moves, key=catch), "DIVE")

    # 枚举接下来两个决策周期，检查中途支撑和制动后的落点。
    early, late, ahead = surface(.20), surface(.48), surface(.92)
    best, move, stop = math.inf, 0j, p
    for d in moves:
        u = 3.55*d + wind
        q = p + .11*v + .09*u
        speed = .26*v + .74*u
        first = .5*risk(q, early, .20) + .15*abs(d)
        for e in MOVES:
            u2 = 3.55*e + wind
            end = q + .13*speed + .15*u2
            # 抓地较弱时，上一周期的速度会保留更久。
            slip = p + .23*v + .15*u + .10*u2 + .10j*me["slope"]
            value = first + risk(end, late, .48) + .23*abs(e-d)
            value += .6*risk(slip, late, .48) + .36*risk(end+.35*wind, ahead, .75)
            if value < best:
                best, move, stop = value, d, end
    if ready and abs(z+.46*vz) < .90 and abs(lead) < .8 and (left <= 16 or
            min((abs(stop-a) for a in late), default=4) > .97):
        return action(steer(.78), "JUMP")
    return action(move)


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
    if not ground and vy <= 0:
        level = max(0, min(level, math.floor((y+.09)/3.1)))
    ice = mode == "ice" and level == 1
    tiles = "".join(s["tiles"])
    ttl = [9999 if a != "0" else 0 for a in tiles]
    for key, end in s["expires"].items():
        i = int(key)
        if ttl[i]:
            ttl[i] = max(0, end-tick)
    step_hp = s["iceStep"]
    health = [3*step_hp]*91
    for key, hp in s["iceRemaining"].items():
        i = int(key)
        if ttl[i]:
            health[i%91] = hp
            if i in feet:
                ttl[i] = 4*hp
    left = max((ttl[i] for i in feet), default=s["brickLifetime"])
    foes = [(complex(b["x"], b["z"]), complex(b["vx"], b["vz"]), b["y"])
            for n, b in enumerate(s["players"]) if n != s["you"] and b["alive"]]
    if roll:
        return roller(s, me, p, v, ttl, foes, ready, left)
    radius = 2.05 if mode == "grab" else 1.48
    close = [(a, u) for a, u, h in foes if abs(h-y) < 1.5 and
             min(abs(a-p), abs(a-p+.28*(u-v))) < radius]
    danger = bool(close)

    rescue = rim_save(p, v, level, ttl, health, ice, ground, ready, left, me["stagger"])
    if rescue:
        return rescue

    def plan(layer, t, walk=False, dive=False, launch=False):
        # 预测落点和落地后制动距离，分别估算惯性与可控位移。
        if launch:
            drift, reach = .19, 3.10
        elif walk:
            drift, reach = .11, 3.55*(t-.11)
        else:
            drift, reach = air(t)
        if dive:
            reach += 2.8*drift
        center = p + drift*v
        base = 91*layer
        thin = mode == "ice" and layer == 1
        rivals = [(a, a+u*min(.52, t)) for a, u, h in foes
                  if abs(h-3.1*layer) < 1.95]
        safe = [ttl[base+i] > 60*t+36 and (not thin or health[i] >= 2*step_hp)
                for i in range(91)]
        room = [sum(safe[j] for j in adj) for adj in NEAR]
        best, aim = -math.inf, -p
        for i, dest in enumerate(POS):
            life = ttl[base+i]-60*t
            if life <= 2 or base+i in feet:
                continue
            score = 0
            if abs(dest-center) > reach+1.65:
                continue
            exits = [j for j in NEAR[i] if safe[j]]
            score += .39*room[i] + .10*sum(room[j] for j in exits)
            if not exits:
                score -= 1.7
            outer = max(0, edge(dest)-6.85)
            score -= .013*abs(dest)**2 + (3.2 if thin else 1.6)*outer
            if layer and ttl[base-91+i] <= 60*t+36:
                score -= 4.8 if thin else .8
            if thin:
                score -= .53*(3*step_hp-health[i])
                score += .32*sum(ttl[j] > 60*t+36 for j in NEAR[i])
                if not walk and not dive and exits:
                    j = max(exits, key=lambda j: room[j]-abs(POS[j]-center)
                            + 3*(ttl[j] > 60*t+36))
                    dest += .38*(POS[j]-dest)
            if outer and not walk and not launch:
                dest -= .36*outer*dest/abs(dest)
            if life < 60:
                score -= (60-life)*.12
            for a, b in rivals:
                dist = min(abs(dest-a)+.55*t, abs(dest-b))
                score -= 1.15*max(0, 3.4-dist) + 5*max(0, radius-dist)
            delta = dest-center
            cost = abs(delta)
            miss = max(0, cost-reach)
            if ground and danger and (walk or launch or dive):
                # 落点空闲时，起步路线仍可能和对手相交。
                d = DIR[direction(delta)]
                early = p+.15*v+(.54 if dive else .32)*d
                for a, u in close:
                    gap = abs(early-a-.20*u)
                    score -= 5*max(0, (1.24 if mode == "grab" else .94)-gap)
            if dive and not thin:
                # 同时检查触地位置和恢复滑行的位置。
                u = v+2.8*DIR[direction(delta)]
                error = max(abs(dest-p-.48*u), abs(dest-p-.61*u))
                if life < 23 or error > .83:
                    continue
                score -= 1.6*error
            if thin and dive:
                # 飞扑有固定冲量，过近或偏离六个方向的落点也可能错过。
                landing = min(abs(delta-(2.8*drift+.35)*d) for d in DIR)
                miss = max(miss, landing-.50)
            if miss > .91:
                continue
            score -= 2.1*cost + 7*miss + 20*miss**2
            if score > best:
                best, aim = score, delta
        return best, aim

    def intercept(top, speed):
        # 上层只能勉强够到时，提前寻找下层可靠的接应砖。
        spare = None
        for layer in range(top, -1, -1):
            dh = y-3.1*layer
            floor = -.055 if mode == "ice" and layer == 1 else -.13
            if dh < floor and (speed <= 0 or speed*speed + 30*dh < 0):
                continue
            t = max(.03, flight(dh, speed))
            score, aim = plan(layer, t)
            if score == -math.inf:
                continue
            if abs(aim) <= air(t)[1]+.72:
                return aim
            if spare is None:
                spare = aim
        return spare if spare is not None else -p-.2*v

    if not ground:
        return action(intercept(2, vy))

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
    if not ready:
        if run == -math.inf and level and left <= 14:
            return action(intercept(level-1, vy))
        return action(step)
    # 普通跳依赖起跳速度。低速受压或即将断砖时优先找短扑落点。
    slow = not ice and abs(v) < 1.15 and tick < 1752
    t = max(.4, flight(y-3.1*level, 6+vy))
    score, jump = plan(level, t)
    fragile = ice and (left <= 18 or me["stagger"] or run < -6)
    if slow or fragile or score < -4:
        value, dive = plan(level, .52, dive=True)
        if slow and value > -8 or fragile and value > -9 and value >= run-3:
            return action(dive, "DIVE")
    if slow and left > 14 and run > -7:
        return action(step)
    if ice and run > -6 and not danger and left > 12:
        return action(step)
    if score < -4:
        if value > score+2.4 and (value > -12 or score == -math.inf):
            return action(dive, "DIVE")
        if run > score+2 and run > -7:
            return action(step)
        if score == -math.inf and level:
            jump = intercept(level-1, 6+vy)
    return action(jump, "JUMP")


if __name__ == "__main__":
    print('{"ready":1}', flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(json.loads(line))), flush=True)
