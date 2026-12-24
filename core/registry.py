import importlib
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")


def read_json(path):
    packed=path if path.suffix==".gz" else path.with_suffix(path.suffix+".gz")
    if path.suffix==".gz" or (not path.exists() and packed.is_file()):
        with gzip.open(packed,"rt",encoding="utf-8") as stream:return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def discover(root=ROOT):
    games = {}
    for path in sorted((root / "games").glob("*/*/manifest.json")):
        item = read_json(path)
        category, key = path.parts[-3:-1]
        if not all(SLUG.fullmatch(x) for x in (category, key)) or (category, key) != (item["category"], item["id"]):
            raise ValueError(f"游戏标识与目录不一致: {path}")
        if key in games:
            raise ValueError(f"重复游戏 ID: {key}")
        games[key] = (path.parent, item)
    return games


def game_module(manifest):
    return importlib.import_module(f"games.{manifest['category']}.{manifest['id']}.engine")


def entrants(folder):
    bots = []
    for path in sorted((folder / "bots").glob("*/meta.json")):
        bot = read_json(path)
        if bot["id"] != path.parent.name or not SLUG.fullmatch(bot["id"]):
            raise ValueError(f"选手标识与目录不一致: {path}")
        bots.append((path.parent, bot))
    return bots


def new_game(category, key, name, root=ROOT):
    if not all(SLUG.fullmatch(x) for x in (category, key)) or key in discover(root):
        raise ValueError("分类和游戏 ID 应为唯一的小写英文标识")
    path = root / "games" / category / key
    path.mkdir(parents=True, exist_ok=False)
    write_json(path / "manifest.json", {"id": key, "category": category, "name": name,
               "version":"0.1.0", "status":"draft", "minPlayers":4, "maxPlayers":8, "defaultPlayers":4})
    (path / "engine.py").write_text('"""实现 docs/ADDING_A_GAME.md 中的 Engine 契约后启用。"""\n', encoding="utf-8")
    (path / "RULES.md").write_text(f"# {name}\n\n填写观察、动作、结算顺序和胜负规则。\n", encoding="utf-8")
    (path / "bots").mkdir()
    return path
