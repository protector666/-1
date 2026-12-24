"""Paired offline control matches. No league results, wall-clock limits or Bot I/O."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from .bots.tactics import play
from .engine_v5 import Engine, MODES

ROSTER = ("edge_conserver", "island_cutter", "random_walker", "space_maximizer")


def trial(job):
    mode, seed, rotation, variant = job
    lineup = [ROSTER[(rotation+i)%4] for i in range(8)]
    game = Engine(seed, lineup, mode)
    # Change only phases. Preserve spawn points AND the original tie-break order.
    if variant == "phase":
        old = game.phases[:]
        game.phases = old[1:]+old[:1]
        for p,phase in zip(game.players,game.phases):
            p["phase"] = phase
        game._snapshot()
    focus = seed % 8  # Across four rotations every policy occupies the test seat.
    counts = [Counter() for _ in lineup]
    while not game.done:
        actions = {}
        for s in game.decision_seats():
            obs = dict(game.observation(),you=s)
            actions[s] = play(lineup[s],obs,physics=variant!="blind" or s!=focus)
            counts[s][actions[s]["type"]] += 1
        for e in game.step(actions):
            if e["type"] == "fault":
                raise AssertionError((job,e))
            if "seat" in e:
                counts[e["seat"]][e["type"]] += 1
            if e["type"]=="collision":
                for i in e["seats"]:
                    counts[i]["collision"] += 1
    rows = []
    for p in game.standings():
        i = p["seat"]
        rows.append(dict(seat=i,policy=p["bot"],phase=game.phases[i],rank=p["rank"],
                         ticks=p["out"] or game.tick,events=dict(counts[i]),alive=p["out"] is None))
    return dict(mode=mode,seed=seed,rotation=rotation,variant=variant,focus=focus,rows=rows)


def summarize(matches):
    groups = defaultdict(Counter)
    for match in matches:
        mode,variant = match["mode"],match["variant"]
        for row in match["rows"]:
            keys = []
            if variant!="blind":
                keys.extend([f"seat/{row['seat']+1}",f"phase/{row['phase']}",row["policy"]])
            if variant!="phase" and row["seat"]==match["focus"]:
                keys.extend(["focus", "focus/"+row["policy"]])
            for key in keys:
                c = groups[f"{mode}/{variant}/{key}"]
                c.update(row["events"])
                c.update(n=1,ranks=row["rank"],wins=int(row["rank"]==1),ticks=row["ticks"],
                         survivors=int(row["alive"]))
    def stats(c):
        n=c["n"]
        return dict(entries=n,winRate=c["wins"]/n,meanRank=c["ranks"]/n,seconds=c["ticks"]/60/n,
                    survived=c["survivors"]/n,falls=c["fall"]/n,collisions=c["collision"]/n,
                    recoveryRate=c["recover"]/c["imbalance"] if c["imbalance"] else None,
                    grabRate=c["grab"]/c["GRAB"] if c["GRAB"] else None,
                    grabs=c["grab"],jump=c["jump"],dive=c["dive"])
    return {key:stats(c) for key,c in sorted(groups.items())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds",type=int,default=30)
    p.add_argument("--start",type=int,default=4101)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.seeds<1 or not 1<=args.workers<=32:
        p.error("invalid seed count or worker count")
    jobs=[(mode,seed,i,v) for seed in range(args.start,args.start+args.seeds)
          for mode in sorted(MODES) for i in range(4) for v in ("base","phase","blind")]
    args.out.mkdir(parents=True,exist_ok=True)
    matches=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool, (args.out/"games.jsonl").open("w",encoding="utf8") as stream:
        for m in pool.map(trial,jobs):
            print(json.dumps(m,separators=(",",":")),file=stream,flush=True)
            matches.append(m)
    report=dict(count=len(matches),first=args.start,seeds=args.seeds,stats=summarize(matches))
    (args.out/"summary.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(len(matches))


if __name__=="__main__":
    main()
