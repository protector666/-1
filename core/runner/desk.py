"""Private chat-entry league. The public tournament exporter cannot see these files."""
from collections import Counter
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import secrets
import threading

from core.adapters import isolated
from core.registry import ROOT, discover, read_json, write_json
from .ledger import reconstruct, save_inputs, snapshot_characters
from .tournament import match, select_roster


def digest(source):
    return sha256(source.encode()).hexdigest()


def atomic(path, data):
    tmp = path.with_suffix(".pending")
    write_json(tmp,data)
    os.replace(tmp,path)


def schedule(players, modes, base, blocks):
    for mode in modes:
        for seed in range(base,base+blocks):
            for offset in range(len(players)):
                yield mode, seed, players[offset:]+players[:offset]


class Desk:
    def __init__(self, game, directory, *, legacy=False):
        self.game=game
        self.root=Path(directory)
        if not legacy:
            self.root.mkdir(parents=True,exist_ok=True)
        self.key,self.info=next((k,info) for k,(p,info) in discover().items() if p==game.FOLDER)
        self.path=self.root/"league.json"
        self.guard=threading.RLock()
        self.pause=threading.Event()
        self.queue=[]
        self.job=None
        self.error=""
        self.thread=None
        self.legacy=legacy
        if legacy:
            if not self.path.exists():
                raise ValueError("找不到历史存档")
            edition=read_json(self.path)["edition"]
            if edition not in ("EP01-S1","EP01-S2","EP01-S3"):
                raise ValueError("不支持的历史赛制")
            old=(ROOT/"player_pack"/(edition+".txt")).read_text(encoding="utf8").rstrip()
            self.pack=[old[:old.index("【2/3")].rstrip(),old[old.index("【2/3"):old.index("【3/3")].rstrip(),old[old.index("【3/3"):]]
        else:
            self.pack=game.packet()
        self.checksum=digest("\n\n".join(self.pack)+"\n")
        if self.path.exists():
            self.data=read_json(self.path)
            if self.data["task"]!=self.checksum:
                raise RuntimeError("题包发生变化，请恢复原版本再继续本届赛事")
        else:
            self.data=dict(task=self.checksum,edition=game.FORMAT,version=self.info["version"],
                           players={uid:dict(name=name,versions=[],locked=False)
                                    for uid,name in game.IDS.items()},final=None,showcase=None)
            self.save()

    def require_current(self):
        if self.legacy:
            raise ValueError("历史赛制仅供查阅")

    def save(self):
        self.require_current()
        atomic(self.path,self.data)

    def state(self):
        with self.guard:
            return json.loads(json.dumps(dict(**self.data,active=self.job,error=self.error,
                waiting=len(self.queue),modes=self.game.MODES,
                earlyFinal=self.early_final(),
                rounds=self.game.ROUNDS,legacy=self.legacy,
                updateNotice=getattr(self.game,"UPDATE","") if not self.legacy else "",
                revealed=self.game.BLIND if (self.data.get("showcase") or {}).get("tables") else {},
                **self.game.config(self.game.MODES,self.data["edition"]))))

    def participant(self, uid):
        if not isinstance(uid,str) or uid not in self.data["players"]:
            raise ValueError("未知选手")
        return self.data["players"][uid]

    def revision(self, uid, v):
        versions=self.participant(uid)["versions"]
        if type(v)!=int or not 1<=v<=len(versions):
            raise ValueError("未知提交版本")
        return versions[v-1]

    def file(self, uid, v):
        return self.root/uid/("v"+str(v))/"bot.py"

    def source(self, uid, v):
        rev=self.revision(uid,v)
        source=self.file(uid,v).read_text(encoding="utf8")
        if digest(source)!=rev["hash"]:
            raise ValueError(f"{uid} V{v} 与提交摘要不符，已中止")
        return source

    def check(self, paste):
        self.require_current()
        code=isolated.extract(paste)
        isolated.verify(code,self.game.verification_cases(),self.game.engine.validate)
        return code

    def submit(self, uid, v, paste, model, strategy, channel, *, plan=None, notes="", conditions=None):
        with self.guard:
            p=self.participant(uid)
            versions=p["versions"]
            if p["locked"] or len(versions)>=4 or type(v)!=int or v!=len(versions)+1:
                raise ValueError("提交次序已变化或选手已封卷，请刷新")
            if versions and not versions[-1].get("report"):
                raise ValueError("请先完成上一轮测试")
            if (not isinstance(model,str) or not model.strip() or len(model)>80 or
                    not isinstance(strategy,str) or len(strategy)>1200 or
                    channel not in ("免费","订阅","未知")):
                raise ValueError("请填写实际模型、渠道和不超过 1200 字的战术说明")
            self.require_current()
            expected="订阅" if uid in self.game.GUEST else "免费"
            if channel!=expected:
                raise ValueError(f"本届 {p['name']} 的参赛渠道为{expected}，请核实提交来源")
            if not isinstance(notes,str) or len(notes)>500:
                raise ValueError("开发记录最多 500 字")
            if conditions is None:
                conditions={}
            flags=("thinking","tools","interrupted")
            if (not isinstance(conditions,dict) or not set(conditions)<=set(flags) or
                    any(value not in ("是","否","未显示") for value in conditions.values())):
                raise ValueError("请核对深度思考、额外工具和额度中断记录")
            conditions={key:conditions.get(key,"未显示") for key in flags}
            plan=self.game.check_plan(v,plan,self.game.MODES)
            source=self.check(paste)
            path=self.file(uid,v)
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_text(source,encoding="utf8",newline="\n")
            versions.append(dict(v=v,model=model.strip(),strategy=strategy.strip(),channel=channel,
                                 hash=digest(source),done=0,total=self.game.ROUNDS[v-1],plan=plan,
                                 notes=notes.strip(),conditions=conditions))
            self.save()

    def interview(self,uid,stage,text=None):
        with self.guard:
            self.require_current()
            p=self.participant(uid)
            if stage not in ("before","after") or not p["locked"]:
                raise ValueError("封卷后方可采访")
            if stage=="before" and self.data["final"] is not None:
                raise ValueError("比赛已经开始，不能补写赛前预测")
            if stage=="after" and not (self.data.get("showcase") or {}).get("tables"):
                raise ValueError("请等待挑战赛结束")
            prompt=self.game.interview(uid,stage,{k:self.data[k] for k in self.game.PHASES})
            if text is not None:
                if not isinstance(text,str) or not text.strip() or len(text)>4000:
                    raise ValueError("请粘贴 1 到 4000 字采访原文")
                p[stage]=text.strip()
                self.save()
            return {"prompt":prompt}

    def early_final(self):
        return getattr(self.game,"EARLY_FINAL",{}).get(self.data["edition"],{})

    def final_version(self, uid):
        p=self.participant(uid)
        v=p.get("sealedVersion",4)
        if v!=4 and v!=self.early_final().get(uid):
            raise ValueError("封卷版本未经批准")
        if len(p["versions"])!=v or not self.revision(uid,v).get("report"):
            raise ValueError("封卷版本与测试记录不一致")
        return v

    def freeze(self, uid, version=None):
        with self.guard:
            self.require_current()
            p=self.participant(uid)
            v=4 if version is None else version
            if type(v)!=int or (v!=4 and self.early_final().get(uid)!=v):
                raise ValueError("该选手须完成 V4 合规赛")
            if len(p["versions"])!=v or not p["versions"][-1].get("report"):
                raise ValueError(f"请先完成 V{v} 测试并确认版本")
            if v!=4 and p["versions"][-1]["done"]!=p["versions"][-1]["total"]:
                raise ValueError("提前封卷须完成该轮全部测试")
            self.source(uid,v)
            p["sealedVersion"]=v
            p["locked"]=True
            self.save()

    def start(self, action, uid=None):
        with self.guard:
            if self.job or self.queue:
                raise ValueError("已有任务在运行")
            self.require_current()
            if action in self.game.PHASES:
                phase=self.game.PHASES[action]
                if action=="showcase" and not (self.data["final"] or {}).get("tables"):
                    raise ValueError("先完成免费冠军赛")
                if not all(p["locked"] for p in self.data["players"].values()):
                    raise ValueError("为防止看到赛果后再改程序，请先封存全部选手的参赛版本")
                for key in self.data["players"]:
                    self.source(key,self.final_version(key))
                if self.data[action] is None:
                    base=1_000_000+list(self.game.PHASES).index(action)*500_000_000
                    seed=secrets.randbelow(490_000_000)+base
                    rounds=self.game.config(self.game.MODES)["phases"][action]["total"]
                    self.data[action]=dict(total=rounds,done=0)
                    atomic(self.root/(action+"-draw.json"),dict(seed=seed))
                    self.save()
                if self.data[action].get("tables"):
                    raise ValueError("该阶段已经完成，不能重赛")
                self.queue=[(action,0)]
            else:
                if action not in ("practice","all"):
                    raise ValueError("未知赛程")
                ids=list(self.game.IDS) if action=="all" else [uid]
                work=[]
                for key in ids:
                    versions=self.participant(key)["versions"]
                    if versions and not versions[-1].get("report"):
                        work.append((key,len(versions)))
                if not work:
                    raise ValueError("没有待测版本")
                self.queue=work
            self.error=""
            self.pause.clear()
            self.thread=threading.Thread(target=self.worker,daemon=True)
            self.thread.start()

    def worker(self):
        try:
            while True:
                with self.guard:
                    if self.pause.is_set() or not self.queue:
                        return
                    uid,v=self.queue.pop(0)
                    self.job={"id":uid,"v":v}
                self.series(uid,v)
        except Exception as exc:
            with self.guard:
                self.error=f"已暂停，可从已存场次继续。{str(exc)[:300]}"
        finally:
            with self.guard:
                self.job=None
                self.queue=[]

    def lineup(self,uid,v,plan):
        competitors=self.game.PHASES[uid]["ids"] if not v else [uid]
        ids={k for _,_,order,_ in plan for k in order}
        if not v and ids!=set(competitors):
            raise ValueError("阶段名单错误")
        coaches=ids-set(competitors)
        known=coaches.intersection(self.game.COACHES)
        roster=select_roster(self.game.FOLDER,sorted(known)) if known else {}
        for key in sorted(coaches-known):
            roster[key]=(self.game.FOLDER,self.game.coach_info(key))
        if any(meta["kind"]!="baseline" for _,meta in roster.values()):
            raise ValueError("陪练区不能有参赛选手")
        for key in competitors:
            selected=v or self.final_version(key)
            rev=self.revision(key,selected)
            roster[key]=(self.source(key,selected),dict(**self.game.player(key),
                          model=rev["model"],sha256=rev["hash"]))
        return roster

    def series(self, uid,v):
        self.require_current()
        competition=uid in self.game.PHASES
        path=self.root/uid if competition else self.file(uid,v).parent
        path.mkdir(parents=True,exist_ok=True)
        with self.guard:
            if competition:
                data=self.data[uid]
                seed=read_json(self.root/(uid+"-draw.json"))["seed"]
                plan=list(self.game.final_schedule(uid,self.game.MODES,seed))
            else:
                data=self.revision(uid,v)
                plan=list(self.game.practice_schedule(uid,v,data["plan"],self.game.MODES))
            if len(plan)!=data["total"]:
                raise ValueError("排赛总量与已登记场次不一致")
            roster=self.lineup(uid,v,plan)
        bots=[b for _,b in roster.values()]
        fingerprint=digest(json.dumps(plan,sort_keys=True))
        if (path/"season.json").exists():
            meta=read_json(path/"season.json")
            if meta["fixture"]!=fingerprint or meta["bots"]!=bots or meta["task"]!=self.checksum:
                raise ValueError("赛程、参赛程序或题包已改变，拒绝混用存档")
        else:
            characters=snapshot_characters(path,bots)
            for b in bots:
                c=characters[b["id"]]
                c.update(id=b["id"],name=b["name"])
                if b["kind"]=="entrant":
                    c.update(color=b["color"],tag=b["tag"])
                else:
                    c.update(tag="陪练")
            sizes=sorted({len(row[2]) for row in plan})
            atomic(path/"season.json",dict(game=self.key,version=self.info["version"],
                   baseSeed=plan[0][1],characters=characters,bots=bots,edition=self.game.FORMAT,
                   players=sizes[-1],sizes=sizes,phase=uid if competition else "practice",
                   matches=data["total"],task=self.checksum,fixture=fingerprint))
        records,metrics=[],[]
        for n,(mode,s,order,kind) in enumerate(plan,1):
            if self.pause.is_set():
                return
            saved=path/"rounds"/f"{n:04d}.json"
            if saved.exists():
                item=read_json(saved)
                rec=item["record"]
                if (rec["seats"],rec["mode"],rec["seed"],rec["group"])!=(order,mode,s,kind):
                    raise ValueError("断点与赛程不符")
            else:
                if n<=data["done"]:
                    raise ValueError("已完成场次的记录缺失")
                rec,replay=match(self.game.engine,roster,self.key,self.info["version"],s,order,n,
                                 mode,port_factory=isolated.port)
                rec["group"]=kind
                item=dict(record=rec)
                if not competition:
                    item["stats"]=dict(self.game.measure(replay,uid),group=kind)
                save_inputs(path,replay)
                atomic(saved,item)
                del replay
            records.append(rec)
            if not competition:
                metrics.append(item["stats"])
            with self.guard:
                if n>data["done"]:
                    data["done"]=n
                    self.save()
        payload="".join(json.dumps(r,separators=(",",":"))+"\n" for r in records)
        (path/"games.jsonl.gz").write_bytes(gzip.compress(payload.encode(),mtime=0))
        picks=[]
        for mode in self.game.MODES:
            group=[r for r in records if r["mode"]==mode]
            best=max(group,key=lambda r:(len(r["tags"]),len(r["marks"]),r["ticks"]))
            picks.append(dict(mode=mode,id=best["id"],ticks=best["ticks"]))
        with self.guard:
            data["picks"]=picks
            if competition:
                result=self.game.tables(records,uid,self.game.MODES)
                result["faults"]=dict(sum((Counter(r["faults"]) for r in records),Counter()))
                atomic(path/"standings.json",result)
                data.update(result)
            else:
                data["report"]=self.game.feedback(v,metrics,data["plan"])
            self.save()

    def replay(self, uid, v, number):
        with self.guard:
            final=isinstance(uid,str) and uid in self.game.PHASES
            data=self.data.get(uid) if final else self.revision(uid,v)
            if not data or not data.get("picks") or type(number)!=int or not 1<=number<=data["total"]:
                raise ValueError("没有该场回放")
            path=self.root/uid if final else self.file(uid,v).parent
        return reconstruct(path,f"match-{number:04d}")
