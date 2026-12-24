"""Codex sparring entry. Compare the best two-step escape from each landing."""
import json
import math
import sys

CELLS = [(q,r) for q in range(-5,6) for r in range(-5,6) if abs(q+r)<=5]
INDEX = {cell:i for i,cell in enumerate(CELLS)}
DIR = [(math.cos(i*math.pi/3),-math.sin(i*math.pi/3)) for i in range(6)]


def choose(obs):
    p=obs["players"][obs["you"]]
    if p["held"] or p["recovery"]:
        return {"type":"STAY"}
    level=p["layer"]
    omega=obs["drumSpeed"]
    enemies=[q for q in obs["players"] if q["alive"] and q["seat"]!=p["seat"] and q["layer"]==level]

    def value(x,z,dt):
        if omega:
            if abs(z)>2.4:
                return -60
            row=round((math.asin(z/2.662)-obs["drumAngle"]-omega*dt)*11/math.tau)
            r=(row+5)%11-5
        else:
            r=round(z/1.5)
        q=round(x/math.sqrt(3)-r/2)
        j=INDEX.get((q,r))
        if j is None or obs["tiles"][level][j]=="0":
            return -60
        key=str(91*level+j)
        ttl=obs["expires"].get(key,9999)-obs["tick"]-60*dt
        if ttl<=0:
            return -60
        reserve=min(1,ttl/36)
        if obs["iceStep"] and level==1:
            reserve=obs["iceRemaining"].get(key,3*obs["iceStep"])/(3*obs["iceStep"])
        space=min((math.hypot(x-a["x"]-dt*a["vx"],z-a["z"]-dt*a["vz"]) for a in enemies),default=4)
        return 4*reserve+min(2,space)-abs(z)*(1.9 if omega else .04)

    moves=[("MOVE",.32,.10,.76)]
    if p["canJump"] and not p["cd"]:
        moves += [("JUMP",.8,.64,.51),("DIVE",.52,.43,1.62)]
    best=(-math.inf,0,"MOVE")
    for d,(dx,dz) in enumerate(DIR):
        for kind,t,coast,reach in moves:
            x=p["x"]+p["vx"]*coast+dx*reach
            z=p["z"]+p["vz"]*coast+dz*reach
            score=value(x,z,t)
            routes=[value(x+1.4*a,z+1.4*b,t+.4) for a,b in DIR if a*dx+b*dz>-.8]
            score+=max(routes)*.48+.42*sum(v>0 for v in routes)
            score+=.15*(dx*p["vx"]+dz*p["vz"])
            if kind!="MOVE":
                score-=.72 if kind=="JUMP" else 1.85
            best=max(best,(score,d,kind))
    return {"type":best[2],"dir":best[1]}


if __name__=="__main__":
    print('{"ready":1}',flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(json.loads(line))),flush=True)
