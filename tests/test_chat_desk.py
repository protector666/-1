"""EP01 private event. Fake score records test bookkeeping only, never written to a season."""
from collections import Counter
from importlib import import_module
import json
import os
import sys
import pytest

from core.adapters import isolated
from core.registry import ROOT, read_json
from core.runner import desk
from core.runner.tournament import match

game=import_module("games.arcade.hex-a-gone.desk")
starter=(ROOT/"player_pack/starter/bot.py").read_text(encoding="utf8")


def test_chat_packet_is_real_and_current():
    packet=game.packet()
    assert len(packet)==3
    assert ("\n\n".join(packet)+"\n").encode()==(ROOT/"player_pack/EP01.txt").read_bytes()
    sample=json.loads(next(x for x in packet[2].splitlines() if x.startswith("{")))
    assert sample==json.loads(json.dumps(next(game.examples())))
    assert sample["protocol"]==6 and len(sample["players"])==8
    assert "Kimi" in packet[0] and game.IDS["kimi"]=="Kimi"
    assert "kimi" not in game.GUEST and game.player("kimi")["tag"]=="免费选手"
    assert all(s["players"][s["you"]]["phase"]==s["tick"]%12 for s in game.examples())


def test_code_copy_and_rejections():
    fence=chr(96)*3
    md=f"策略说明\n{fence}python\n{starter}{fence}\n结束"
    assert isolated.extract(md)==starter
    for invalid in (md+"\n"+md,"",fence+"python\nincomplete","x"*110000,"abc\0"):
        with pytest.raises(ValueError):
            isolated.extract(invalid)


@pytest.mark.parametrize("phase,total", [("final",640),("showcase",320)])
@pytest.mark.parametrize("base",[673,1000003,1508244])
def test_seats_neighbors_and_draw(phase,total,base):
    spec=game.PHASES[phase]
    ids=set(spec["ids"])
    guests=set(game.GUEST)
    free=set(game.PHASES["final"]["ids"])
    assert {"kimi","gpt_free","gemini_free"}<=free and len(free)==8
    assert free.isdisjoint(guests) and guests=={"gpt","gemini"}
    assert ids==(free if phase=="final" else free|guests)
    rows=list(game.final_schedule(phase,game.MODES,base))
    assert len(rows)==total and rows==list(game.final_schedule(phase,game.MODES,base))
    assert len({seed for _,seed,_,_ in rows})==total//8
    pairs,byes=Counter(),Counter()
    for m in game.MODES:
        counts,played=Counter(),Counter()
        group=[r for r in rows if r[0]==m]
        assert len(group)==total//5
        for i in range(0,len(group),8):
            block=group[i:i+8]
            assert len({r[1] for r in block})==1
            ring=block[0][2]
            assert len(set(ring))==len(ring)==8 and set(ring)<=ids
            if phase=="showcase":
                assert guests<=set(ring)
                byes[frozenset(free-set(ring))]+=1
            for seats in zip(*(r[2] for r in block)):
                assert set(seats)==set(ring)
            played.update(ring)
            counts.update(frozenset((a,b)) for a,b in zip(ring,ring[1:]+ring[:1]))
        assert len(counts)==len(ids)*(len(ids)-1)//2
        assert set(counts.values())==({4,5} if phase=="final" else {1,2})
        assert {played[k] for k in free}==({16} if phase=="final" else {6})
        if phase=="showcase":
            assert {played[k] for k in guests}=={8}
        pairs.update(counts)
    if phase=="final":
        assert set(pairs.values())=={22,23}
    else:
        assert len(byes)==28 and set(byes.values())=={1,2}


def test_practice_baseline_selection_and_limits():
    modes=game.MODES
    plan=game.parse_plan("滚筒｜大师\ngrab|截岛豆|抢拍豆|漫步豆|先知豆",modes)
    long="训练申请一\n玩法：旋转滚筒\n指定对手：猎手豆、记忆豆、全能豆、先知豆\n训练数量：10 场\n训练申请二\n玩法：抓人特别赛\n指定对手：截岛豆、抢拍豆、漫步豆、先知豆"
    assert game.parse_plan(long,modes)==plan
    with pytest.raises(ValueError):
        game.parse_plan(long.replace("10 场","20 场"),modes)
    assert len(game.CATALOG)==15 and set(game.BLIND).isdisjoint(game.CATALOG)
    assert set(plan[0]["bots"])==set(game.PRESETS["大师"])
    schedules=[list(game.practice_schedule("deepseek",v,plan if v in (2,3) else [],modes)) for v in range(1,5)]
    assert [len(x) for x in schedules]==game.ROUNDS==[35,70,105,35]
    assert schedules[0]==schedules[3]
    for i,rows in enumerate(schedules,1):
        assert rows[:30]==schedules[0][:30]
        assert all(k=="common" and len(o)==6 for _,_,o,k in rows[:30])
        assert sum(k=="eight" and len(o)==8 for _,_,o,k in rows)==(40 if i==3 else 0)
        assert sum(k=="blind" and set(game.BLIND)<=set(o) for _,_,o,k in rows)==[5,20,15,5][i-1]
        if i in (2,3):
            for j,g in enumerate(plan):
                for m,_,order,k in rows[len(rows)-20+j*10:len(rows)-10+j*10]:
                    assert k=="choice" and m==g["mode"] and set(order)=={"deepseek",*g["bots"]}
        for _,_,o,k in rows:
            assert set(o).intersection(game.IDS)=={"deepseek"}
    for txt in (None,"grab|新手","grab|大师\nclassic|乱跑豆|乱跑豆|乱跑豆|乱跑豆",
                "ice|新手\ngrab|千问|猎手豆|心机豆|极限豆","roller|新手\nother|大师",
                "roller|新手\nice|mask_a|漫步豆|探路豆|拓荒豆"):
        with pytest.raises(ValueError):
            game.parse_plan(txt,modes)
    with pytest.raises(ValueError):
        game.check_plan(4,plan,modes)
    assert [len(s["players"]) for s in game.verification_cases()]==[5]*5+[6]*5+[8]*5


def test_separate_leaderboards_and_duels():
    rows=[dict(mode="grab",standings=[dict(bot=k,rank=i+1) for i,k in enumerate(order)])
          for _,_,order,_ in game.final_schedule("showcase",["grab"],188)]
    result=game.tables(rows,"showcase",["grab"])
    duels=result["duels"]["all"]
    assert duels["games"]==64 and duels["freeWin"]==48
    assert duels==result["duels"]["grab"]
    assert all(r["perGame"]==4 and r["rank"]==1 for r in result["tables"]["all"])
    for a,others in duels["ahead"].items():
        for b,wins in others.items():
            games=wins+duels["ahead"][b][a]
            guest_count=sum(uid in game.GUEST for uid in (a,b))
            assert games in ({32,40},{48},{64})[guest_count]
        if a not in game.GUEST:
            expected=sum(next(p["rank"] for p in r["standings"] if p["bot"]==a) <
                         min(p["rank"] for p in r["standings"] if p["bot"] in game.GUEST)
                         for r in rows if any(p["bot"]==a for p in r["standings"]))
            assert duels["both"][a]==expected
    with pytest.raises(ValueError):
        game.tables(rows,"final",["grab"])
    free=[dict(mode="grab",standings=[dict(bot=k,rank=i+1) for i,k in enumerate(game.PHASES["final"]["ids"])])]
    with pytest.raises(ValueError):
        game.tables(free,"showcase",["grab"])
    assert [r["points"] for r in game.tables(free,"final",["grab"])["tables"]["all"]]==[10,7,5,4,3,2,1,0]


def test_guests_rank_by_exact_rates():
    records=[dict(standings=[dict(bot="gpt",rank=2),dict(bot="gpt_free",rank=1)]),
             dict(standings=[dict(bot="gpt",rank=3)])]
    table=game.rankings(records)
    assert [(r["id"],r["points"],r["perGame"]) for r in table]==[("gpt_free",10,10),("gpt",12,6)]


def test_free_accounts_do_not_overwrite_guests(tmp_path,monkeypatch):
    d=desk.Desk(game,tmp_path)
    monkeypatch.setattr(isolated,"verify",lambda *args:None)
    for uid in ("gpt","gemini"):
        free=uid+"_free"
        assert game.player(free)["tag"]=="免费选手" and game.player(uid)["tag"]=="特邀嘉宾"
        with pytest.raises(ValueError,match="渠道"):
            d.submit(free,1,starter,uid,"","订阅")
        d.submit(free,1,starter,uid,"","免费")
        d.submit(uid,1,starter+"# guest\n",uid,"","订阅")
        assert d.file(uid,1)!=d.file(free,1) and d.source(uid,1)!=d.source(free,1)
    assert "EP01-S4" in d.state()["updateNotice"]


def test_s3_packet_and_roster_preserved(tmp_path):
    packet=(ROOT/"player_pack/EP01-S3.txt").read_text(encoding="utf8")
    assert desk.digest(packet)=="6b1ba146f876dcb93149b9e1fe7c2fabd0956b65414161b083d1b53585c78b2a"
    desk.atomic(tmp_path/"league.json",dict(task=desk.digest(packet),edition="EP01-S3",players={},final=None))
    d=desk.Desk(game,tmp_path,legacy=True)
    phases=d.state()["phases"]
    assert [p["total"] for p in phases.values()]==[660,320]
    assert "gpt_free" not in phases["showcase"]["ids"] and not d.state()["updateNotice"]
    with pytest.raises(ValueError):
        d.start("showcase")


def test_archive_is_read_only(tmp_path):
    older=(ROOT/"player_pack/EP01-S1.txt").read_text(encoding="utf8")
    assert desk.digest(older)=="4df640094e725d4c7b47e74ebedab6529b00da8079a3c7d4e8a264f213c21cc5"
    desk.atomic(tmp_path/"league.json",dict(task=desk.digest(older),edition="EP01-S1",players={},final=None))
    d=desk.Desk(game,tmp_path,legacy=True)
    assert d.state()["legacy"]
    with pytest.raises(ValueError,match="只|仅"):
        d.start("final")
    with pytest.raises(ValueError):
        d.save()


def test_s2_uses_original_roster_and_packet(tmp_path):
    packet=(ROOT/"player_pack/EP01-S2.txt").read_text(encoding="utf8")
    assert desk.digest(packet)=="e19d96113c0e8b9128d1218d10ef70d52bafe0f22a90687a1fdea33807518a72"
    desk.atomic(tmp_path/"league.json",dict(task=desk.digest(packet),edition="EP01-S2",players={},final=None))
    d=desk.Desk(game,tmp_path,legacy=True)
    phases=d.state()["phases"]
    assert "kimi" not in phases["showcase"]["ids"]
    assert [p["total"] for p in phases.values()]==[700,280]
    with pytest.raises(ValueError):
        d.start("showcase")


def test_kimi_enters_as_free_player(tmp_path,monkeypatch):
    d=desk.Desk(game,tmp_path)
    monkeypatch.setattr(isolated,"verify",lambda *args:None)
    with pytest.raises(ValueError,match="渠道"):
        d.submit("kimi",1,starter,"Kimi","","订阅")
    d.submit("kimi",1,starter,"Kimi","","免费")
    assert d.revision("kimi",1)["channel"]=="免费"
    for uid,p in d.data["players"].items():
        p["locked"]=uid!="kimi"
    with pytest.raises(ValueError,match="封存"):
        d.start("final")
    for v in range(1,5):
        rows=list(game.practice_schedule("kimi",v,None,game.MODES))
        for _,_,order,_ in rows:
            assert len(set(order))==len(order)
            assert set(order).intersection(game.IDS)=={"kimi"}
        lineup=d.lineup("kimi",1,rows)
        assert lineup["kimi"][1]["kind"]=="entrant"


def test_points_and_draws():
    ids=list(game.PHASES["final"]["ids"])
    records=[dict(standings=[dict(bot=uid,rank=i+1) for i,uid in enumerate(order)])
             for _,_,order in desk.schedule(ids,["ice"],1,1)]
    assert [r["points"] for r in game.rankings(records[:1])]==[10,7,5,4,3,2,1,0]
    assert {r["rank"] for r in game.rankings(records)}=={1}
    assert sum(r["points"] for r in game.rankings(records))==256


def test_report_measures_correct_participant():
    r=read_json(game.FOLDER/"results/seasons/e6abf62c766bed1a14af/replays/match-0002.json")
    # Use the second instance of the winning strategy as a distinct participant.
    r["seats"][5]="sample"
    s=game.measure(r,"sample")
    assert s["seat"]==5 and s["rank"]==1
    assert s["counts"]["recover"]>=1 and s["counts"]["collision"]==1
    assert "V2" in game.feedback(1,[s])["text"]
    for name,_,_ in game.CATALOG.values():
        assert name in game.feedback(1,[s])["text"]
    selected=[dict(s,group="choice",rank=n) for n in (1,2) for _ in range(10)]
    report=game.feedback(2,selected,game.check_plan(2,None,game.MODES))
    assert "10/10 胜" in report["text"] and "0/10 胜" in report["text"]
    assert "V5" not in game.feedback(4,[s])["text"]


def test_freeze_and_integrity(tmp_path,monkeypatch):
    d=desk.Desk(game,tmp_path)
    monkeypatch.setattr(isolated,"verify",lambda *args:None)
    def store(v):
        d.submit("gpt",v,starter,"fixture","","订阅")
    with pytest.raises(ValueError):
        d.start("final")
    with pytest.raises(ValueError):
        d.participant("../bots")
    with pytest.raises(ValueError,match="渠道"):
        d.submit("gpt",1,starter,"fixture","","免费")
    with pytest.raises(ValueError):
        d.interview("gpt","before")
    with pytest.raises(ValueError,match="深度思考"):
        d.submit("gpt",1,starter,"fixture","","订阅",conditions={"thinking":"未知值"})
    store(1)
    assert d.revision("gpt",1)["conditions"]["thinking"]=="未显示"
    with pytest.raises(ValueError):
        store(2)
    for i in range(1,5):
        if i>1:
            store(i)
        with pytest.raises(ValueError):
            d.freeze("gpt")
        d.revision("gpt",i)["report"]={"games":35}
    d.freeze("gpt")
    with pytest.raises(ValueError):
        store(5)
    other=desk.Desk(game,tmp_path)
    assert other.participant("gpt")["locked"]
    other.file("gpt",4).write_text("changed")
    with pytest.raises(ValueError,match="摘要"):
        other.source("gpt",4)


def test_kimi_only_can_seal_real_v2(tmp_path,monkeypatch):
    d=desk.Desk(game,tmp_path)
    monkeypatch.setattr(isolated,"verify",lambda *args:None)
    for uid in ("kimi","gpt"):
        for v in (1,2):
            d.submit(uid,v,starter,str(v),"","免费" if uid=="kimi" else "订阅")
            row=d.revision(uid,v)
            row["report"]={"games":row["total"]}
        with pytest.raises(ValueError):
            d.freeze(uid,2)
        row["done"]=row["total"]
    with pytest.raises(ValueError):
        d.freeze("gpt",2)
    d.freeze("kimi",2)
    other=desk.Desk(game,tmp_path)
    assert other.final_version("kimi")==2
    assert not other.file("kimi",3).exists()
    with pytest.raises(ValueError):
        other.submit("kimi",3,starter,"fixture","","免费")
    other.file("kimi",2).write_text("changed")
    with pytest.raises(ValueError,match="摘要"):
        other.source("kimi",other.final_version("kimi"))


@pytest.mark.parametrize("kimi_version",[2,4])
def test_private_final_pauses_resumes_scores_once(tmp_path,monkeypatch,kimi_version):
    d=desk.Desk(game,tmp_path)
    monkeypatch.setattr(isolated,"verify",lambda *args:None)
    for uid in game.IDS:
        last=kimi_version if uid=="kimi" else 4
        for v in range(1,last+1):
            d.submit(uid,v,starter,f"fixture-{v}","","订阅" if uid in game.GUEST else "免费")
            row=d.revision(uid,v)
            row["done"]=row["total"]
            row["report"]={"games":row["total"]}
        d.freeze(uid,last)
    seen=[]
    def measured(module,roster,key,version,seed,order,n,mode,port_factory):
        assert set(roster)==set(game.PHASES[phase]["ids"]) and all(b["kind"]=="entrant" for _,b in roster.values())
        assert roster["kimi"][1]["model"]==f"fixture-{kimi_version}"
        assert port_factory is isolated.port
        seen.append((mode,seed,order))
        rec=dict(id=f"match-{n:04d}",mode=mode,seed=seed,seats=order,marks=[],faults={},
                 ticks=1,tags=[],standings=[dict(bot=k,rank=i+1) for i,k in enumerate(order)])
        if n==8:
            d.pause.set()
        return rec,dict(rec,frames=[{}])
    monkeypatch.setattr(desk,"match",measured)
    assert not d.state()["revealed"]
    with pytest.raises(ValueError):
        d.start("showcase")
    with pytest.raises(ValueError):
        d.interview("gpt","after")
    d.interview("gpt","before","test")
    for phase,num,points in [("final",640,2560),("showcase",320,1280)]:
        seen.clear()
        d.start(phase)
        d.thread.join()
        assert not d.error and d.data[phase]["done"]==8 and len(seen)==8
        d=desk.Desk(game,tmp_path)
        with pytest.raises(ValueError):
            d.interview("gpt","before","edit")
        d.start(phase)
        d.thread.join()
        assert not d.error
        assert len(seen)==num
        assert Counter(m for m,_,_ in seen)=={m:num//5 for m in game.MODES}
        for row in d.data[phase]["tables"]["all"]:
            assert row["points"]==(points if phase=="final" or row["id"] in game.GUEST else 960)
            assert row["rank"]==1 and row["perGame"]==4
        assert len(d.data[phase]["tables"])==6
        assert bool(d.state()["revealed"])==(phase=="showcase")
        with pytest.raises(ValueError):
            d.start(phase)
    assert "免费冠军赛" not in d.interview("gpt","after","post")["prompt"]
    assert "免费冠军赛" in d.interview("qwen","after")["prompt"]
    assert "靠后场次" in d.interview("deepseek","after")["prompt"]
    assert d.participant("gpt")["before"]=="test"
    assert {r["points"] for r in d.data["final"]["tables"]["all"]}=={2560}


def test_unavailable_never_runs_on_host(monkeypatch):
    monkeypatch.setattr(sys,"platform","unsupported")
    with pytest.raises(isolated.BoxUnavailable):
        isolated.IsolatedBot(starter).decide({})


@pytest.mark.skipif(sys.platform!="win32" or not os.environ.get("ARENA_BOX_TEST"),
                    reason="requires local Windows AppContainer")
def test_windows_appcontainer_and_real_lineup():
    from core.adapters.win_box import WindowsBox
    # Trusted diagnostic probes the OS boundary, independent of source checks.
    test_file=(ROOT/"player_pack/README.md")
    assert test_file.exists()
    p=WindowsBox(f"""import sys
try:
    open({str(test_file)!r}).read(1)
    print("unexpected access")
except PermissionError:
    print("denied")
""")
    try:
        assert p.stdout.readline().strip()==b"denied"
    finally:
        p.kill()
        p.wait()
        p.stdin.close()
        p.stdout.close()
    isolated.verify(starter,game.verification_cases(),game.engine.validate)
    for code in ("import os","open('test')","import subprocess","not a program!","print('bad')",
                 starter.replace('return {"type": "STAY"}','while True: pass')):
        with pytest.raises(ValueError):
            isolated.verify(code,game.examples(),game.engine.validate)
    ids=[f"sample{i}" for i in range(8)]
    sources=[(game.FOLDER/"bots"/k/"bot.py").read_text(encoding="utf8")
             for k in ("route_planner","tempo_duelist")]
    roster={uid:(sources[i%2],{"kind":"entrant"}) for i,uid in enumerate(ids)}
    for n in (5,6,8):
        record,r=match(game.engine,roster,"hex-a-gone","6.0.0",8301,ids[:n],1,"grab",port_factory=isolated.port)
        assert not record["faults"]
        assert len(record["standings"])==n
        if n==8:
            assert any(e["type"]=="grab" for f in r["frames"] for e in f["events"])
