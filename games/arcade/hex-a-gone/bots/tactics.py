"""Second house roster, using only the public observation."""
import math

# Bots run out of process, and also in the offline controlled experiments.
if __package__:
    from .policy import INDEX, NEIGHBORS
else:
    from policy import INDEX, NEIGHBORS


def play(style, obs, physics=True):
    p = obs["players"][obs["you"]]
    if p["held"] or p["recovery"]:
        return {"type": "STAY"}
    hunter = style == "island_cutter"
    survivor = style == "space_maximizer"
    patient = style == "edge_conserver"
    balance = style == "random_walker"
    x, z, vx, vz = (p[k] for k in ("x", "z", "vx", "vz"))
    layer = max(0, p["layer"])
    board = obs["tiles"][layer]
    drum = obs["mode"] == "roller"
    omega = obs.get("drumSpeed", .4)
    ice = obs.get("iceStep", 0) if layer == 1 else 0
    rivals = [q for q in obs["players"] if q["alive"] and q["seat"] != p["seat"]
              and abs(p["y"]-q["y"]) < 1.1]
    deadlines = obs["expires"] if physics else {}
    def remaining(key):
        return deadlines.get(str(key), 9999) - obs["tick"]

    support = [k for k in p["support"] if k >= 0] if physics else []
    urgent = bool(support) and max(map(remaining, support)) <= 13
    unsteady = physics and (len(support)==1 or p["stagger"] or abs(p["lean"][0])>.25)
    brake = p["brake"] if physics else 0
    slope = p["slope"] if physics else 0
    if hunter and not urgent and p["grabEnabled"] and not p["grabCd"]:
        for q in sorted(rivals, key=lambda a: math.hypot(x-a["x"],z-a["z"])):
            if (not q["grabCd"] and abs(q["y"]-p["y"])<.73 and
                .05 < math.hypot(x-q["x"],z-q["z"]) < 1.1):
                return {"type":"GRAB", "dir":round(-math.atan2(q["z"]-z,q["x"]-x)*3/math.pi)%6}

    speed = math.hypot(vx,vz)
    can_jump = p["canJump"] and not p["cd"]
    # Conserve a fresh foothold, but never wait on a breaking or unsupported tile.
    if patient and physics and p["grounded"] and not unsteady and not drum and support:
        if min(map(remaining,support)) > 32 and (speed > 2.3 or brake > .35) and not rivals:
            return {"type":"STAY"}
    options = [("MOVE",.32)]
    if can_jump:
        options.extend([("JUMP",.78),("DIVE",.52)])
    best = (-math.inf,0,"MOVE")
    for d in range(6):
        dx, dz = math.cos(d*math.pi/3), -math.sin(d*math.pi/3)
        along = dx*vx + dz*vz
        for kind,dt in options:
            if kind=="MOVE":
                coast = (.18 + .06*brake) if physics and along < 0 else .09
                travel = 3.55*(dt-coast)
            else:
                coast = dt*.76
                travel = (.55 if kind=="JUMP" else 1.66)
            tx, tz = x+vx*coast+dx*travel, z+vz*coast+dz*travel
            if drum:
                azimuth = math.asin(max(-1,min(1,tz/2.662)))
                row = round((azimuth-obs["drumAngle"]-omega*dt)*11/math.tau)
                r = (row+5)%11-5
            else:
                r = round(tz/1.5)
            q = round(tx/math.sqrt(3)-r/2)
            j = INDEX.get((q,r))
            if j is None:
                continue
            remaining_time = remaining(layer*91+j)-math.ceil(60*dt)
            safe = board[j]!="0" and remaining_time>0
            open_cells = sum(board[k]!="0" and remaining(layer*91+k)>dt*60 for k in NEIGHBORS[j])
            score = (int(board[j])*1.8 if safe else -30) + open_cells*(.95 if survivor else .28)
            if ice and safe:
                reserve = obs["iceRemaining"].get(str(layer*91+j), 3*ice)
                # A hard landing can shatter already cracked ice. Prefer a stride.
                score -= max(0, (6 if kind!="MOVE" else 3)-reserve)*(.95 if survivor else .55)
            score += along*(.25 if not patient else .44)
            if kind!="MOVE":
                score -= (1.6 if kind=="JUMP" else 2.6)
                if urgent: score += 4 if kind=="JUMP" else 2
            if survivor:
                score += .04*max(-40,min(40,remaining_time))
            if unsteady and balance:
                score -= 1.6*(dx*p["lean"][1]-dz*p["lean"][0])
                if kind!="MOVE" and not urgent: score -= 3
            if drum:
                score -= abs(tz)*(2.3 if balance else 1.55)
                score -= dz*slope*(5 if balance else 1.6)
            elif patient:
                score += .25*max(abs(q),abs(r),abs(q+r))
            if rivals and (hunter or survivor):
                distance = min(math.hypot(tx-a["x"]-a["vx"]*dt,tz-a["z"]-a["vz"]*dt) for a in rivals)
                score += min(distance,3)*(-1.4 if hunter else .6)
            best = max(best,(score,d,kind))
    if best[0] == -math.inf:
        return {"type":"STAY"}
    return {"type":best[2],"dir":best[1]}
