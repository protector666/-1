"""Re-run three paired groups, with the same starting positions and controller phases."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from statistics import mean, median

from . import engine, engine_v5
from .fairness import ROSTER
from .bots.tactics import play


def match(job):
    mode, seed, rotation, group = job
    order = [ROSTER[(i+rotation)%4] for i in range(8)]
    ref = engine_v5 if group=="v5" else engine
    world = ref.Engine(seed,order,mode)
    if group=="thin":
        # Candidate 3/6/9, retained only for comparison. Never used for league matches.
        world.ice_step=3
        world._snapshot()
    first_contact={}
    counts = Counter()
    active_at_three = 0
    while not world.done:
        actions = {}
        for seat in world.decision_seats():
            obs = dict(world.observation(),you=seat)
            if group=="rules":
                # Freeze the v5 estimates. Contacts and observations still come from v6.
                for key in ("drumSpeed","brickLifetime","iceStep","iceRemaining"):
                    del obs[key]
                obs["protocol"]=5
            actions[seat]=play(order[seat],obs)
        events=world.step(actions)
        if mode=="ice":
            for k in world.wear:
                first_contact.setdefault(k,world.tick)
        for event in events:
            kind=event["type"]
            if kind=="fault":
                raise AssertionError((job,event))
            counts[kind]+=1
            if kind=="ice" and event["left"]==0:
                counts["shattered"]+=1
                if world.tick-first_contact[91+event["index"]]<12:
                    counts["fastBreak"]+=1
        if world.tick==3*ref.HZ:
            active_at_three=sum(p["alive"] for p in world.players)
    standings=world.standings()
    return dict(mode=mode,seed=seed,rotation=rotation,group=group,ticks=world.tick,
                activeAtThree=active_at_three,events=dict(counts),
                places=[p["seat"] for p in standings],winner=standings[0]["bot"])


def summarize(records):
    result={}
    for mode in ("ice","roller"):
        for group in ("v5","rules","v6"):
            rows=[r for r in records if r["mode"]==mode and r["group"]==group]
            durations=[r["ticks"]/engine.HZ for r in rows]
            wins=Counter(r["places"][0] for r in rows)
            result[mode+"-"+group]=dict(
                games=len(rows),mean=round(mean(durations),3),median=round(median(durations),3),
                timeouts=sum(t==30 for t in durations),underFive=sum(t<5 for t in durations),
                activeAtThree=round(mean(r["activeAtThree"] for r in rows),3),
                seatWins=[wins[i] for i in range(8)],
                policyWins=dict(Counter(r["winner"] for r in rows)),
                perMatch={key:round(mean(r["events"].get(key,0) for r in rows),3)
                          for key in ("collision","recover","shattered","break","jump","dive")})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=int,default=4101)
    p.add_argument("--seeds",type=int,default=30)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--ice-check",action="store_true",help="Compare two ice thresholds on separate seeds")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.seeds<1 or not 1<=args.workers<=32:
        p.error("invalid counts")
    args.out.mkdir(parents=True,exist_ok=True)
    jobs=[(mode,seed,i,group) for seed in range(args.start,args.start+args.seeds)
          for mode in ("roller","ice") for i in range(4) for group in ("v5","rules","v6")]
    if args.ice_check:
        jobs=[("ice",seed,i,g) for seed in range(args.start,args.start+args.seeds)
              for i in range(4) for g in ("thin","v6")]
    records=[]
    with ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(match,jobs):
            records.append(row)
            if len(records)%120==0:
                print(len(records),flush=True)
    data="".join(json.dumps(r,separators=(",",":"))+"\n" for r in records)
    if args.ice_check:
        (args.out/"v6-ice-study.jsonl.gz").write_bytes(gzip.compress(data.encode(),mtime=0))
        return
    (args.out/"v6-pace.jsonl.gz").write_bytes(gzip.compress(data.encode(),mtime=0))
    summary=summarize(records)
    (args.out/"v6-pace.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    for key,r in summary.items():
        print(key,r["mean"],r["timeouts"],r["activeAtThree"],r["perMatch"]["collision"])


if __name__=="__main__":
    main()
