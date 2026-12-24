"""Merge immutable season directories from earlier release data into a static build."""
from pathlib import Path
import re
import shutil

from core.registry import read_json, write_json
from .tournament import digest


def merge_history(target, previous):
    target = Path(target)
    current = read_json(target/"games.json")
    for root in previous:
        root = Path(root)
        old = {item["id"]:item for item in read_json(root/"games.json")}
        for game in current:
            key = game["id"]
            present = {s["season"] for s in game["seasons"]}
            for item in old.get(key,{}).get("seasons",[]):
                season = item["season"]
                if season in present:
                    continue
                if not re.fullmatch("[0-9a-f]{20}",season):
                    raise ValueError("历史赛季编号不合法")
                folder = root/key/season
                files = [p for p in folder.rglob("*") if p.is_file()]
                if any(p.is_symlink() for p in folder.rglob("*")) or digest(files,folder)[:20]!=season:
                    raise ValueError(f"历史赛季校验失败 {season}")
                meta = read_json(folder/"season.json")
                if meta["game"]!=key or meta["version"]!=item["version"]:
                    raise ValueError("历史赛季元数据不匹配")
                shutil.copytree(folder,target/key/season,dirs_exist_ok=True)
                game["seasons"].append(item)
                present.add(season)
    write_json(target/"games.json",current)
    write_json(target/"history.json",{"schema":1,"cumulative":True})
