from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from core.registry import ROOT, discover
from core.runner.tournament import catalog

app = FastAPI(title="豆场赛事 API")


@app.get("/api/games")
def games():
    return catalog()


@app.get("/api/roster")
def characters():
    return FileResponse(ROOT/"assets"/"characters"/"roster.json")


@app.get("/api/games/{key}/{season}/{resource:path}")
def data(key: str, season: str, resource: str):
    entry = discover().get(key)
    import re
    if (not entry or not re.fullmatch(r"[a-f0-9]{20}",season)
            or not re.fullmatch(r"(season|leaderboard|replays|replays/match-[0-9]+)\.json|models/[a-f0-9]{64}\.glb|games\.jsonl\.gz",resource)):
        raise HTTPException(404)
    path = entry[0]/"results"/"seasons"/season/resource
    if not path.is_file() and resource.startswith("replays/"):
        packed=path.with_suffix(".json.gz")
        if packed.is_file():
            return FileResponse(packed,media_type="application/json",headers={"Content-Encoding":"gzip"})
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)


if (ROOT/"web"/"dist").is_dir():
    app.mount("/",StaticFiles(directory=ROOT/"web"/"dist",html=True))
