"""EP01-S2 local practice opponents. All receive only the published observation."""
import json
import math
import random
import sys

# Tier describes the training exercise, not a guaranteed order of strength.
CATALOG = {
    "waiter": ("呆呆豆", "新手", "临近到期才转移"),
    "wander": ("乱跑豆", "新手", "随机选择可走方向"),
    "hopper": ("跳跳豆", "新手", "频繁起跳"),
    "edge_conserver": ("贴边豆", "普通", "沿边节砖"),
    "random_walker": ("漫步豆", "普通", "侧坡平衡"),
    "space_maximizer": ("拓荒豆", "普通", "抢占空地"),
    "route_planner": ("探路豆", "困难", "两步退路"),
    "island_cutter": ("截岛豆", "困难", "拦截争砖"),
    "tempo_duelist": ("抢拍豆", "困难", "预判抢位"),
    "oracle": ("先知豆", "大师", "多步落点搜索"),
    "decoy": ("心机豆", "大师", "诱近再变向"),
    "hunter": ("猎手豆", "大师", "针对失衡对手"),
    "limit": ("极限豆", "大师", "控制起跳余量"),
    "allround": ("全能豆", "大师", "残局切换"),
    "memory": ("记忆豆", "大师", "局内学习对手速度"),
}
BLIND = {"mask_a": "换线截击，按局内时钟交替避让和追击",
         "mask_b": "优先断开接触，落单时保留开阔退路"}
EXTRA = ("waiter","wander","hopper","oracle","decoy","hunter","limit","allround","memory",*BLIND)
CELLS = [(q,r) for q in range(-5,6) for r in range(-5,6) if abs(q+r)<=5]
INDEX = {p:i for i,p in enumerate(CELLS)}
DIRS = [(math.cos(-i*math.pi/3),math.sin(-i*math.pi/3)) for i in range(6)]
R = 1.5/(2*math.sin(math.pi/11))
STAY = {"type":"STAY"}


def choose(style, obs, history):
    me=obs["players"][obs["you"]]
    if me["held"] or me["recovery"]:
        return STAY
    x,z,vx,vz=(me[k] for k in ("x","z","vx","vz"))
    level=me["layer"]
    drum=obs["drumSpeed"]
    clock=obs["tick"]
    can_jump=me["canJump"] and not me["cd"]
    def ttl(tile):
        return obs["expires"].get(str(tile),clock+600)-clock
    runway=max((ttl(k) for k in me["support"] if k>=0),default=0)
    def value(px,pz,t):
        if drum:
            if abs(pz)>R*.94:
                return -40
            angle=math.asin(pz/R)-obs["drumAngle"]-drum*t
            r=(round(angle*11/math.tau)+5)%11-5
        else:
            r=round(pz/1.5)
        i=INDEX.get((round(px/math.sqrt(3)-r*.5),r))
        if i is None or obs["tiles"][level][i]=="0":
            return -40
        k=level*91+i
        left=ttl(k)-t*60
        if left<=0:
            return -40
        ice=obs["iceRemaining"].get(str(k),12)
        return 3+min(1.5,left/32)+min(ice/5,2)-abs(pz)*(1.4 if drum else 0)

    if style in ("waiter","wander","hopper"):
        if style=="waiter" and runway>17 and abs(me["slope"])<.2:
            return STAY
        safe=[i for i,(a,b) in enumerate(DIRS) if value(x+a*1.2,z+b*1.2,.33)>0]
        rng=random.Random(obs["seed"]*2039+clock*11+me["seat"])
        direction=rng.choice(safe) if safe else rng.randrange(6)
        return {"type":"JUMP" if style=="hopper" and can_jump else "MOVE","dir":direction}

    rivals=[p for p in obs["players"] if p["alive"] and p["seat"]!=me["seat"] and abs(p["y"]-me["y"])<1.3]
    def gap(p):
        return math.hypot(p["x"]-x,p["z"]-z)
    if style=="memory":
        for p in rivals:
            a,b=history.get(p["seat"],(0,0))
            history[p["seat"]]=(.6*a+.4*p["vx"],.6*b+.4*p["vz"])
    if style=="allround":
        style="limit" if drum or me["stagger"] else ("hunter" if len(rivals)==1 else "oracle")
    if style=="mask_a":
        style="hunter" if (clock//90)%2 else "decoy"
    target=min(rivals,key=lambda p:gap(p)-(.9 if style=="hunter" and p["stagger"] else 0),default=None)
    if target:
        dx,dz=target["x"]-x,target["z"]-z
        if (style in ("hunter","memory") and me["grabEnabled"] and not me["grabCd"]
                and runway>16 and .03<gap(target)<1.09 and abs(target["y"]-me["y"])<.7):
            return {"type":"GRAB","dir":round(-math.atan2(dz,dx)*3/math.pi)%6}
        a,b=history.get(target["seat"],(target["vx"],target["vz"]))
        tx,tz=target["x"]+.32*a,target["z"]+.32*b
    options=[("MOVE",.32,.85,.09)]
    if can_jump:
        options += [("JUMP",.79,.57,.61),("DIVE",.52,1.6,.45)]
    best=(-math.inf,0,"MOVE")
    for d,(a,b) in enumerate(DIRS):
        for kind,dt,reach,coast in options:
            px,pz=x+a*reach+vx*coast,z+b*reach+vz*coast
            score=value(px,pz,dt)+.18*(a*vx+b*vz)
            if score<-20:
                continue
            if style in ("oracle","mask_b","memory"):
                future=[]
                for u,w in DIRS:
                    if a*u+b*w<-.55:
                        continue
                    fx,fz=px+1.5*u,pz+1.5*w
                    q=value(fx,fz,dt+.45)
                    if style=="oracle" and q>0:
                        q+=.45*max(value(fx+1.4*h,fz+1.4*j,dt+.86) for h,j in DIRS)
                    future.append(q)
                score+=.5*max(future)+.45*sum(v>0 for v in future)
            if target:
                dist=math.hypot(px-tx,pz-tz)
                if style=="hunter":
                    score-=1.65*dist
                elif style=="decoy":
                    score+=(-dist if gap(target)>1.8 else min(dist,3)*1.6)
                else:
                    score+=min(dist,3)*(.95 if style in ("memory","mask_b") else .22)
            if kind!="MOVE":
                score+=3 if 0<runway<=15 else -1.15
                if style=="limit":
                    score+=3.5 if 0<runway<=13 else -2
            if drum:
                score-=b*me["slope"]*2.6+abs(pz)*1.4
            best=max(best,(score,d,kind))
    return {"type":best[2],"dir":best[1]}


if __name__=="__main__":
    memory={}
    print('{"ready":1}',flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(sys.argv[1],json.loads(line),memory)),flush=True)
