"""踏潮步 · 回澜 · EP01-S4 V2"""
import json
import math
import sys


CELLS = [(q, r) for q in range(-5, 6) for r in range(-5, 6) if abs(q+r) <= 5]
POS = [math.sqrt(3)*(q+r/2) + 1.5j*r for q, r in CELLS]
NEAR = [[j for j, b in enumerate(POS) if 0 < abs(a-b) < 1.8] for a in POS]
DIR = [complex(math.cos(d*math.pi/3), -math.sin(d*math.pi/3)) for d in range(6)]
R = 0.75 / math.sin(math.pi/11)


def action(vec, kind="MOVE"):
    if kind == "MOVE" and abs(vec) < .16:
        return {"type": "STAY"}
    d = round(-math.atan2(vec.imag, vec.real)*3/math.pi) % 6
    return {"type": kind, "dir": d}


def flight(height, vy):
    return (vy + math.sqrt(max(0, vy*vy + 30*height))) / 15


def edge(q):
    return max(abs(q.imag), .8660254*abs(q.real)+.5*abs(q.imag))


def roller(s, me, p, v, ttl, foes, ready, left):
    w = s["drumSpeed"]
    z, vz = p.imag, v.imag
    wind = 1j*(R*w + .35*z)
    lead = z + .21*vz + .52*w + .16*me["slope"]
    moves = DIR + [0j]
    if abs(lead) > .63:
        moves = [d for d in DIR if d.imag*lead < -.4]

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
        if abs(lead) > .63:
            return min(moves, key=lambda d: abs(d-aim))
        return aim

    if not me["grounded"]:
        high = math.sqrt(max(0, R*R-z*z))
        return action(steer(max(.06, flight(me["y"]-high, me["vy"]))))

    # 下滑时用飞扑的水平冲量回拉，普通跳会继承下坡速度。
    if ready and abs(lead) > 1.2 and abs(z) > 1 and (
            z*vz > .74 or (abs(z) > 1.64 and z*vz > -.25)):
        pts = surface(.46)
        d = min(moves, key=lambda d: risk(p+.42*(v+2.8*d), pts, .46))
        return action(d, "DIVE")

    # 枚举接下来两个决策周期，检查中途支撑和制动后的落点。
    early, late, ahead = surface(.20), surface(.48), surface(.92)
    best, move, stop = math.inf, 0j, p
    for d in moves:
        u = 3.55*d + wind
        q = p + .11*v + .09*u
        speed = .26*v + .74*u
        first = .5*risk(q, early, .20) + .15*abs(d)
        for e in DIR + [0j]:
            end = q + .13*speed + .15*(3.55*e+wind)
            value = first + risk(end, late, .48) + .23*abs(e-d)
            value += .25*risk(end+.27*wind, ahead, .65)
            if value < best:
                best, move, stop = value, d, end
    if ready and abs(lead) < .88 and (left <= 16 or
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
    danger = any(abs(h-y) < 1.5 and min(abs(a-p), abs(a-p+.28*(u-v))) < radius
                 for a, u, h in foes)

    # 在六边形外沿先消除向外的动量，再考虑普通跳。
    rim, future = edge(p), edge(p+.24*v)
    if rim > 7.05 and future > 7.92 and future >= rim-.04:
        back = min(DIR, key=lambda d: edge(p+.24*v+1.25*d))
        if ground and ready and (future > 8.24 or left < 14) and future > rim+.16:
            pads = [a for i, a in enumerate(POS) if ttl[91*level+i] > 38]
            def rescue(d):
                q = p+.46*(v+2.8*d)
                gap = min((abs(a-q) for a in pads), default=2)
                return edge(q) + 2*max(0, gap-.64)**2
            return action(min((d for d in DIR if edge(p+d) < rim), key=rescue), "DIVE")
        if not ground or left > 13 or not ready:
            return action(back)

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
            if life <= 2 or ((walk or launch or (thin and dive)) and base+i in feet):
                continue
            score = 0
            if abs(dest-center) > reach+1.65:
                continue
            exits = [j for j in NEAR[i] if safe[j]]
            score += .39*room[i] + .10*sum(room[j] for j in exits)
            if not exits:
                score -= 1.7
            score -= .013*abs(dest)**2 + 1.6*max(0, edge(dest)-6.85)
            if layer and ttl[base-91+i] <= 60*t+36:
                score -= 4.8 if thin else .8
            if thin:
                score -= .53*(3*step_hp-health[i])
                score += .32*sum(ttl[j] > 60*t+36 for j in NEAR[i])
                if not walk and not dive and exits:
                    j = max(exits, key=lambda j: room[j]-abs(POS[j]-center)
                            + 3*(ttl[j] > 60*t+36))
                    dest += .38*(POS[j]-dest)
            if life < 60:
                score -= (60-life)*.12
            for a, b in rivals:
                dist = min(abs(dest-a)+.55*t, abs(dest-b))
                score -= 1.15*max(0, 3.4-dist) + 5*max(0, radius-dist)
            delta = dest-center
            cost = abs(delta)
            miss = max(0, cost-reach)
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

    if not ground:
        # 从上往下检查拦截面，已经穿过或够不到的层直接略过。
        for layer in (2, 1, 0):
            dh = y-3.1*layer
            floor = -.055 if mode == "ice" and layer == 1 else -.13
            if dh < floor and (vy <= 0 or vy*vy + 30*dh < 0):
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
    if not ready:
        return action(step)
    if ice:
        if left <= 18 or me["stagger"] or run < -6:
            value, dive = plan(1, .52, dive=True)
            if value > -9 and value >= run-3:
                return action(dive, "DIVE")
        if run > -6 and not danger and left > 12:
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
