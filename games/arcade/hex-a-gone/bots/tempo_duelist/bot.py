"""Codex sparring entry. Intercept an opponent's next step, dash only with support."""
import json
import math
import sys

CELLS = [(q,r) for q in range(-5,6) for r in range(-5,6) if abs(q+r)<=5]
INDEX = {cell:i for i,cell in enumerate(CELLS)}


def choose(obs):
    me=obs["players"][obs["you"]]
    if me["held"] or me["recovery"]:
        return {"type":"STAY"}
    x,z=me["x"],me["z"]
    rivals=[p for p in obs["players"] if p["alive"] and p["seat"]!=me["seat"] and abs(p["y"]-me["y"])<1.2]
    rival=min(rivals,key=lambda p:math.hypot(x-p["x"],z-p["z"]),default=None)
    tx,tz=-x*.25,-z*.25
    runway=max((obs["expires"].get(str(k),9999)-obs["tick"] for k in me["support"] if k>=0),default=0)
    if rival:
        dx,dz=rival["x"]-x,rival["z"]-z
        if (me["grabEnabled"] and not me["grabCd"] and not rival["grabCd"]
                and .04<math.hypot(dx,dz)<1.09 and abs(me["y"]-rival["y"])<.7 and runway>14):
            return {"type":"GRAB","dir":round(-math.atan2(dz,dx)*3/math.pi)%6}
        tx=rival["x"]+rival["vx"]*.31
        tz=rival["z"]+rival["vz"]*.31

    drum=obs["drumSpeed"]
    best=(-math.inf,0,"MOVE")
    for d in range(6):
        dx,dz=math.cos(d*math.pi/3),-math.sin(d*math.pi/3)
        actions=[("MOVE",.29,.77,.08)]
        if me["canJump"] and not me["cd"]:
            actions.extend([("DIVE",.52,1.62,.46),("JUMP",.79,.48,.63)])
        for kind,t,reach,coast in actions:
            px=x+dx*reach+me["vx"]*coast
            pz=z+dz*reach+me["vz"]*coast
            if drum:
                a=math.asin(max(-1,min(1,pz/2.662)))
                r=(round((a-obs["drumAngle"]-t*drum)*11/math.tau)+5)%11-5
            else:
                r=round(pz/1.5)
            j=INDEX.get((round(px/math.sqrt(3)-r/2),r))
            if j is None:
                continue
            key=str(91*me["layer"]+j)
            state=int(obs["tiles"][me["layer"]][j])
            if obs["expires"].get(key,9999)-obs["tick"]<=60*t+4:
                state=0
            score=(1.2*state if state else -35)-1.75*math.hypot(px-tx,pz-tz)
            if drum:
                score-=3.1*abs(pz)+dz*me["slope"]*2
            if kind=="DIVE":
                score+=.8 if rival and math.hypot(tx-x,tz-z)>2.1 else -2.6
            elif kind=="JUMP":
                score+=2 if runway<=13 else -1.2
            best=max(best,(score,d,kind))
    return {"type":best[2],"dir":best[1]}


if __name__=="__main__":
    print('{"ready":1}',flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(json.loads(line))),flush=True)
