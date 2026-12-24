"""EP01-S4 contest format. No changes to the v6 player observation or physics."""
from collections import Counter
from fractions import Fraction
from random import Random
import re

from .sparring import CATALOG, BLIND, EXTRA

S2_FREE = ("deepseek","qwen","doubao","grok","claude")
S3_FREE = (*S2_FREE,"kimi")
FREE = (*S3_FREE,"gpt_free","gemini_free")
GUEST = ("gpt","gemini")
NAMES = dict(deepseek="DeepSeek",qwen="千问",doubao="豆包",grok="Grok",claude="Claude",kimi="Kimi",
             gpt_free="GPT 免费",gemini_free="Gemini 免费",gpt="GPT",gemini="Gemini")
PHASES = {
    "final": dict(label="免费冠军赛", ids=FREE, blocks=16, points=[10,7,5,4,3,2,1,0]),
    "showcase": dict(label="嘉宾挑战赛", ids=FREE+GUEST, blocks=8, points=[10,7,5,4,3,2,1,0]),
}
ROUNDS = [35,70,105,35]
COACHES = ["edge_conserver","island_cutter","random_walker","route_planner",
           "space_maximizer","tempo_duelist"]
LEVELS = ["新手","普通","困难","大师"]
PRESETS = {
    "新手":["waiter","wander","hopper","edge_conserver"],
    "普通":["random_walker","edge_conserver","space_maximizer","island_cutter"],
    "困难":["route_planner","island_cutter","tempo_duelist","space_maximizer"],
    "大师":["oracle","memory","hunter","allround"],
}
DEFAULT = [dict(mode="roller",bots=PRESETS["困难"]),dict(mode="grab",bots=PRESETS["普通"])]
TYPES = dict(common="固定对照",blind="隐藏对手",eight="八人混战",choice="自选专项")
FORMAT = "EP01-S4"


def config(modes,edition=FORMAT):
    phases=PHASES
    if edition=="EP01-S3":
        phases={
            "final":dict(label="免费冠军赛",ids=S3_FREE,blocks=22,points=[10,7,4,2,1,0]),
            "showcase":dict(label="嘉宾挑战赛",ids=S3_FREE+GUEST,blocks=8,points=[10,7,5,4,3,2,1,0]),
        }
    if edition in ("EP01-S1","EP01-S2"):
        phases={
            "final":dict(label="免费冠军赛",ids=S2_FREE,blocks=28,points=[10,6,3,1,0]),
            "showcase":dict(label="嘉宾挑战赛",ids=S2_FREE+GUEST,blocks=8,points=[10,7,5,3,2,1,0]),
        }
        if edition=="EP01-S1":
            phases["final"]=dict(phases["showcase"],label="S1 七人赛",blocks=28)
    return dict(phases={k:dict(**p,seats=len(p["points"]),total=len(modes)*len(p["points"])*p["blocks"]) for k,p in phases.items()},
                catalog=CATALOG,presets=PRESETS,defaultPlan=DEFAULT,guests=GUEST)


def parse_plan(text, modes):
    if not isinstance(text,str) or len(text)>2000:
        raise ValueError("请粘贴两行训练申请")
    lines=[x.strip() for x in text.strip().splitlines() if x.strip()]
    # Also accept the longer two-request form used in the organizer guide.
    if any(re.match(r"^玩法[：:]",line) for line in lines):
        selected=[]
        for line in lines:
            key,_,value=line.replace("：",":").partition(":")
            if key=="玩法":
                selected.append([value.strip()])
            elif key=="指定对手" and selected:
                selected[-1].append(value.strip())
            elif key=="训练数量" and value.strip().replace(" ","") not in ("10场","10"):
                raise ValueError("每组训练固定为 10 场")
        lines=["|".join(fields) for fields in selected]
    if len(lines)!=2:
        raise ValueError("请提供两行申请，每行填一个玩法和四名不同的公开陪练")
    names={v[0]:k for k,v in CATALOG.items()}
    titles={v:k for k,v in modes.items()}
    titles.update({"旋转滚筒":"roller","滚筒":"roller","薄冰":"ice","窄桥":"bridge","抓人":"grab","经典":"classic"})
    plan=[]
    for line in lines:
        fields=re.split(r"[|｜、，,\s：:]+",line)
        label,*bots=fields
        if len(bots)==1 and bots[0] in PRESETS:
            bots=PRESETS[bots[0]]
        plan.append(dict(mode=titles.get(label,label),bots=[names.get(b,b) for b in bots]))
    return check_plan(2,plan,modes)


def check_plan(v,plan,modes):
    if v not in (2,3):
        if plan not in (None,[]):
            raise ValueError("只有 V2、V3 可申请自选练习")
        return []
    if plan is None:
        plan=DEFAULT
    if not isinstance(plan,list) or len(plan)!=2:
        raise ValueError("必须有两组自选练习，每组 10 场")
    valid=[]
    for group in plan:
        if not isinstance(group,dict) or not isinstance(group.get("mode"),str) or group["mode"] not in modes:
            raise ValueError("请指定有效玩法")
        bots=group.get("bots")
        if (not isinstance(bots,list) or len(bots)!=4 or
                not all(isinstance(k,str) and k in CATALOG for k in bots) or len(set(bots))!=4):
            raise ValueError("每组须选择四名不同的公开陪练，不能指定隐藏对手或正式选手")
        valid.append(dict(mode=group["mode"],bots=sorted(bots)))
    return valid


def rotations(order):
    for i in range(len(order)):
        yield order[i:]+order[:i]


def even_rings(pool):
    """Hold one player fixed and rotate a zigzag over the other n-1 players.

    Each pair is adjacent twice over n-1 rings. Consecutive rings share no
    adjacent pair for our six- and eight-player draws.
    """
    size=len(pool)-1
    offsets=[0]
    for k in range(1,size//2+1):
        offsets.extend((-k,k))
    return [[pool[-1],*(pool[(shift+i)%size] for i in offsets)] for shift in range(size)]


# Rows are eight seats before rotation. Row i omits free slots i and
# (i+1)%8. Slots 8 and 9 are the guests. Each pair is adjacent 1 or 2
# times per mode, each free player sits out twice, each guest plays all.
CHALLENGE_RINGS=(
    (8,2,5,4,6,7,9,3), (8,9,0,4,5,7,3,6),
    (8,0,6,9,4,7,1,5), (8,7,2,9,5,6,0,1),
    (8,0,2,7,1,6,9,3), (8,2,1,4,3,0,7,9),
    (8,5,0,9,1,3,2,4), (8,4,9,5,3,6,2,1),
)


def challenge_schedule(modes,base):
    rng=Random(base)
    pool=list(FREE)
    rng.shuffle(pool)
    # Five rings of bye pairs give every free pair 1 or 2 shared byes.
    for m,(mode,ring) in enumerate(zip(modes,even_rings(pool))):
        guests=list(GUEST)
        rng.shuffle(guests)
        ids=ring+guests
        templates=list(CHALLENGE_RINGS)
        rng.shuffle(templates)
        for i,template in enumerate(templates):
            order=[ids[j] for j in template]
            if rng.randrange(2):
                order.reverse()
            for seats in rotations(order):
                yield mode,base+m*len(templates)+i,seats,"showcase"


def final_schedule(phase,modes,base):
    if phase=="showcase":
        yield from challenge_schedule(modes,base)
        return
    spec=PHASES[phase]
    pool=list(spec["ids"])
    rng=Random(base)
    full,rest=divmod(spec["blocks"],len(pool)-1)
    rng.shuffle(pool)
    tail=even_rings(pool)
    for m,mode in enumerate(modes):
        rings=[]
        for _ in range(full):
            rng.shuffle(pool)
            rings.extend(even_rings(pool))
        # Deal the remainder across all five modes from one shuffled deck.
        rings.extend(tail[(m*rest+j)%len(tail)] for j in range(rest))
        rng.shuffle(rings)
        for i,ring in enumerate(rings):
            order=ring[::-1] if rng.randrange(2) else ring
            seed=base+m*spec["blocks"]+i
            for seats in rotations(order):
                yield mode,seed,seats,phase


def practice_schedule(uid,v,plan,modes):
    """All participants see identical benchmark conditions, including in V1 and V4."""
    def block(mode,seed,names,kind):
        order=[uid,*names]
        Random(seed).shuffle(order)
        for seats in rotations(order):
            yield mode,seed,seats,kind

    plan=check_plan(v,plan,modes)
    for i,mode in enumerate(modes):
        pool=COACHES[i:]+COACHES[:i]
        yield from block(mode,11000+i,pool[:5],"common")
    hidden=["grab","roller","bridge","ice"][:{1:1,2:4,3:3,4:1}[v]]
    for i,mode in enumerate(hidden):
        pool=COACHES[i:]+COACHES[:i]
        yield from block(mode,12000+list(modes).index(mode),[*BLIND,*pool[-2:]],"blind")
    if v==3:
        for i,mode in enumerate(modes):
            yield from block(mode,13000+i,[*COACHES,"oracle"],"eight")
    for i,group in enumerate(plan):
        for j in range(2):
            yield from block(group["mode"],14000+2*i+j,group["bots"],"choice")


def tables(records,phase,modes):
    spec=PHASES[phase]
    for r in records:
        ids={p["bot"] for p in r["standings"]}
        n=len(spec["points"])
        if (len(ids)!=n or not ids.issubset(spec["ids"]) or
                (phase=="showcase" and not set(GUEST)<=ids) or
                ("seats" in r and set(r["seats"])!=ids) or
                sorted(p["rank"] for p in r["standings"])!=list(range(1,n+1))):
            raise ValueError("计分名单或名次与赛制不符")
    groups={"all":records,**{m:[r for r in records if r["mode"]==m] for m in modes}}
    result=dict(tables={m:rankings(rows,spec["points"]) for m,rows in groups.items()})
    # One difficult round per entrant, with match-wide events explicitly distinguished.
    clips={}
    for record in records:
        if not record.get("id"):
            continue
        for p in record["standings"]:
            uid=p["bot"]
            if uid not in clips or p["rank"]>clips[uid]["rank"]:
                end=p.get("out") or record["ticks"]
                clips[uid]=dict(id=record["id"],mode=record["mode"],rank=p["rank"],tick=end,
                    reason=p.get("reason",""),marks=[m for m in record["marks"] if m["tick"]<=end][-3:])
    result["clips"]=clips
    if phase=="showcase":
        result["duels"]={m:duels(rows) for m,rows in groups.items()}
    return result


def rankings(records,points=None):
    data={}
    for game in records:
        scale=points or PHASES["final"]["points"]
        for p in game["standings"]:
            row=data.setdefault(p["bot"],dict(id=p["bot"],points=0,wins=0,rankSum=0,games=0))
            row["points"]+=scale[p["rank"]-1]
            row["wins"]+=int(p["rank"]==1)
            row["rankSum"]+=p["rank"]
            row["games"]+=1
    def key(r):
        # Use exact rates: in the challenge guests play 320 and free entries 240 games.
        return (Fraction(-r["points"],r["games"]),Fraction(-r["wins"],r["games"]),
                Fraction(r["rankSum"],r["games"]))
    table=sorted(data.values(),key=key)
    for i,r in enumerate(table):
        r["rank"]=table[i-1]["rank"] if i and key(table[i-1])==key(r) else i+1
        r["perGame"]=round(r["points"]/r["games"],4)
        r["average"]=round(r["rankSum"]/r["games"],2)
    return table


def duels(rows):
    ahead={a:{b:0 for b in NAMES if a!=b} for a in NAMES}
    both=Counter({k:0 for k in FREE})
    sweep=free_win=0
    for r in rows:
        places={p["bot"]:p["rank"] for p in r["standings"]}
        first=min(places[k] for k in GUEST)
        sweep+=int(first>3)
        free_win+=int(first>1)
        for a in places:
            if a in FREE:
                both[a]+=int(places[a]<first)
            for b in places:
                if a==b:
                    continue
                ahead[a][b]+=int(places[a]<places[b])
    return dict(games=len(rows),ahead=ahead,both=both,freeSweep=sweep,freeWin=free_win)


def coach_info(uid):
    if uid not in EXTRA:
        raise ValueError("未知陪练")
    name=CATALOG[uid][0] if uid in CATALOG else ("神秘甲" if uid=="mask_a" else "神秘乙")
    return dict(id=uid,name=name,kind="baseline",character=COACHES[EXTRA.index(uid)%len(COACHES)],
                command=["{python}","-u","sparring.py",uid])
