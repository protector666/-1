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
    p = cmds.add_parser("run")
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
    p = cmds.add_parser("export")
    p.add_argument("--out",type=Path,default=ROOT/"web"/"public"/"data")
    p = cmds.add_parser("serve")
    p.add_argument("--port",type=int,default=8000)
    args = parser.parse_args()
    try:
        if args.cmd == "list":
            print(json.dumps(catalog(),ensure_ascii=False,indent=2))
        elif args.cmd == "new-game":
            print(new_game(args.category,args.id,args.name))
        elif args.cmd == "run":
            print(run(args.game,args.matches,args.workers,args.seed,args.players,
                      min(10,args.matches) if args.keep is None else args.keep,args.mode))
        elif args.cmd == "score":
            folder = current(discover()[args.game][0])
            if not folder:
                parser.error("请先运行锦标赛")
            with gzip.open(folder/"games.jsonl.gz","rt",encoding="utf-8") as stream:
                print(json.dumps(score(map(json.loads,stream)),ensure_ascii=False,indent=2))
        elif args.cmd == "export":
            export(args.out)
        else:
            import uvicorn
            uvicorn.run("core.server:app",host="127.0.0.1",port=args.port)
    except (ValueError, KeyError, FileExistsError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
