import argparse
import gzip
import json
from pathlib import Path
from .registry import ROOT, discover, new_game
from .runner.tournament import catalog, current, export, run
from .scoring.ratings import score


def main():
    parser = argparse.ArgumentParser(prog="python -m core.cli")
    cmds = parser.add_subparsers(dest="cmd",required=True)
    cmds.add_parser("list")
    schedule = cmds.add_parser("schedule")
    schedule.add_argument("--episode",required=True)
    p = cmds.add_parser("run")
    p.add_argument("--bots",nargs="+",help="指定本届 Bot ID，按 ID 排序轮换")
    p.add_argument("--entrants-only",action="store_true",help="仅允许正式选手，每名选手每局一席")
    p.add_argument("--mode",help="赛制标识，默认读取游戏 manifest")
    p.add_argument("--game",default="hex-a-gone")
    for name,default in (("matches",60),("workers",4),("seed",1001),("players",None),("keep",None)):
        p.add_argument("--"+name,type=int,default=default)
    p = cmds.add_parser("score")
    p.add_argument("--game",default="hex-a-gone")
    p = cmds.add_parser("new-game")
    p.add_argument("--category",required=True)
    p.add_argument("--id",required=True)
    p.add_argument("--name",required=True)
    p = cmds.add_parser("reconstruct")
    p.add_argument("season",type=Path)
    p.add_argument("match")
    p.add_argument("--out",type=Path)
    p = cmds.add_parser("export")
    p.add_argument("--previous",type=Path,nargs="*",default=[])
    p.add_argument("--out",type=Path,default=ROOT/"web"/"public"/"data")
    p = cmds.add_parser("serve")
    p.add_argument("--port",type=int,default=8000)
    args = parser.parse_args()
    try:
        if args.cmd == "schedule":
            from .registry import SLUG
            games = [(k,m) for k,(_,m) in discover().items() if m.get("episode")==args.episode and m["status"]=="active"]
            if len(games)!=1:
                raise ValueError("每期必须指定一个活动游戏")
            key,info=games[0]
            modes=[m for m in info.get("modes",{}) if m!=info.get("defaultMode")]
            if not all(SLUG.fullmatch(m) for m in modes):
                raise ValueError("赛制标识无效")
            print(key,*modes)
        elif args.cmd == "list":
            print(json.dumps(catalog(),ensure_ascii=False,indent=2))
        elif args.cmd == "new-game":
            print(new_game(args.category,args.id,args.name))
        elif args.cmd == "run":
            print(run(args.game,args.matches,args.workers,args.seed,args.players,
                      min(10,args.matches) if args.keep is None else args.keep,args.mode,
                      bot_ids=args.bots,entrants_only=args.entrants_only))
        elif args.cmd == "score":
            folder = current(discover()[args.game][0])
            if not folder:
                parser.error("请先运行锦标赛")
            with gzip.open(folder/"games.jsonl.gz","rt",encoding="utf-8") as stream:
                print(json.dumps(score(map(json.loads,stream)),ensure_ascii=False,indent=2))
        elif args.cmd == "reconstruct":
            from .runner.ledger import reconstruct
            result=reconstruct(args.season,args.match)
            if args.out:
                if args.out.resolve().is_relative_to(args.season.resolve()):
                    parser.error("请在原始存档外保存复算结果")
                with args.out.open("x",encoding="utf8") as f:
                    json.dump(result,f,ensure_ascii=False,separators=(",",":"))
            print(json.dumps(result["standings"],ensure_ascii=False))
        elif args.cmd == "export":
            export(args.out)
            from .runner.history import merge_history
            merge_history(args.out,args.previous)
        else:
            import uvicorn
            uvicorn.run("core.server:app",host="127.0.0.1",port=args.port)
    except (ValueError, KeyError, FileExistsError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
