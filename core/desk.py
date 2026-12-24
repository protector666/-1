"""Private organizer API. Deliberately absent from core.server and the public site."""
import argparse
import importlib
import json
import secrets
import socket
import threading
import webbrowser

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
import uvicorn

from core.adapters.isolated import BoxUnavailable
from core.registry import ROOT
from core.runner.desk import Desk, digest

BUILD=ROOT/"web"/"dist-desk"


def service(desk, port):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    host=f"127.0.0.1:{port}"
    token=secrets.token_urlsafe(32)
    busy=threading.Lock()

    @app.middleware("http")
    async def local(request:Request, next_):
        if (request.client is None or request.client.host!="127.0.0.1" or
                request.headers.get("host")!=host or
                request.headers.get("sec-fetch-site","none") not in ("none","same-origin")):
            return JSONResponse({"detail":"仅限本机访问"},403)
        if request.method!="GET" and (
                request.headers.get("origin")!="http://"+host or
                request.headers.get("x-arena")!=token or
                request.headers.get("content-type")!="application/json"):
            return JSONResponse({"detail":"会话失效，请刷新管理台"},403)
        result=await next_(request)
        result.headers.update({"Cache-Control":"no-store","X-Frame-Options":"DENY",
                               "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer",
                               "Content-Security-Policy":"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' data: blob:; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"})
        return result

    @app.get("/session")
    def session():
        return dict(token=token,pack=desk.pack,state=desk.state())

    @app.get("/state")
    def status():
        return desk.state()

    @app.get("/skin/{asset}")
    def skin(asset:str):
        if len(asset)!=68 or not asset.endswith(".glb") or not all(x in "0123456789abcdef" for x in asset[:-4]):
            raise HTTPException(404)
        path=next(desk.root.glob("**/models/"+asset),None)
        if not path:
            raise HTTPException(404)
        return FileResponse(path)

    def command(data):
        action=data.get("action")
        uid,v=data.get("uid"),data.get("v")
        if action=="replay":
            return desk.replay(uid,v,data.get("number"))
        if action=="source":
            return {"source":desk.source(uid,v)}
        desk.require_current()
        if action=="pause":
            desk.pause.set()
            return {}
        if action=="parse":
            return {"plan":desk.game.parse_plan(data.get("text"),desk.game.MODES)}
        if not busy.acquire(False):
            raise ValueError("另一个操作尚未完成")
        try:
            if action=="check":
                return {"hash":digest(desk.check(data.get("code")))}
            if action=="submit":
                desk.submit(uid,v,data.get("code"),data.get("model"),data.get("strategy"),data.get("channel"),
                            plan=data.get("plan"),notes=data.get("notes",""),conditions=data.get("conditions"))
            elif action=="interview":
                return desk.interview(uid,data.get("stage"),data.get("text"))
            elif action in ("practice","all","final","showcase"):
                desk.start(action,uid)
            elif action=="freeze":
                desk.freeze(uid,v)
            else:
                raise ValueError("未识别的操作")
            return {}
        finally:
            busy.release()

    @app.post("/run")
    async def dispatch(request:Request):
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>600000:
                raise HTTPException(413,"内容过长")
            body.extend(chunk)
        try:
            data=json.loads(body)
            if not isinstance(data,dict):
                raise ValueError("需要对象")
            return await run_in_threadpool(command,data)
        except (ValueError,TypeError,RecursionError,BoxUnavailable) as exc:
            raise HTTPException(400,str(exc)[:400]) from exc

    @app.get("/")
    def index():
        return FileResponse(BUILD/"desk.html")

    app.mount("/assets",StaticFiles(directory=BUILD/"assets",check_dir=False))
    return app


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open",action="store_true")
    parser.add_argument("--port",type=int,default=8765)
    archives=parser.add_mutually_exclusive_group()
    for edition in ("EP01-S1","EP01-S2","EP01-S3"):
        archives.add_argument("--archive-"+edition[-2:].lower(),action="store_const",const=edition,
                              dest="archive",help="只读打开 "+edition)
    args=parser.parse_args()
    if not (BUILD/"desk.html").exists():
        parser.error("请先执行 npm --prefix web run desk")
    game=importlib.import_module("games.arcade.hex-a-gone.desk")
    edition=args.archive or game.FORMAT
    desk=Desk(game,ROOT/".local-arena"/edition,legacy=bool(args.archive))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",args.port))
        app=service(desk,args.port)
        server=uvicorn.Server(uvicorn.Config(app,proxy_headers=False,access_log=False))
        if args.open:
            threading.Timer(1,webbrowser.open,args=(f"http://127.0.0.1:{args.port}/",)).start()
        server.run(sockets=[sock])
    desk.pause.set()
    if desk.thread:
        desk.thread.join(timeout=15)


if __name__=="__main__":
    main()
