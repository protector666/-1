"""EP01 chat-entry event. Independent from the v6 physics and historical leaderboards."""
from collections import Counter
import json
from pathlib import Path
from core.registry import ROOT
from . import engine

FOLDER = Path(__file__).parent
# Organizer-approved S4 exception. No invented practice submissions.
EARLY_FINAL = {"EP01-S4": {"kimi": 2}}
MODES = json.loads((FOLDER/"manifest.json").read_bytes())["modes"]
from .league import (COACHES, FORMAT, GUEST, NAMES as IDS, PHASES, ROUNDS, TYPES,
                     CATALOG, PRESETS, BLIND, check_plan, coach_info, config, final_schedule,
                     parse_plan, practice_schedule, rankings, tables)

COLORS = ["#3b68d2","#a073ec","#f28b4b","#696579","#d57169","#1b91c5","#25896b","#885bc7","#42bba0","#558aee"]
SKINS = ["random_walker","edge_conserver","random_walker","island_cutter",
         "island_cutter","space_maximizer","random_walker","island_cutter",
         "space_maximizer","edge_conserver"]
EVENTS = {"jump":"起跳","dive":"飞扑","grab":"抓住对手","caught":"被抓",
          "collision":"相撞","imbalance":"失衡","recover":"救稳","miss":"救步踩空",
          "unsteady":"未稳","depart":"主动离地","breakLoss":"原支撑砖破碎且离地",
          "diveLand":"飞扑同层落地","fault":"程序故障"}


def player(uid):
    i = list(IDS).index(uid)
    return dict(id=uid, name=IDS[uid], color=COLORS[i], kind="entrant",
                character=SKINS[i], tag="特邀嘉宾" if uid in GUEST else "免费选手")


def examples(seats=8):
    for mode in MODES:
        game = engine.Engine(3107,["entrant",*[*COACHES,"oracle"][:seats-1]],mode)
        while 0 not in game.decision_seats():
            game.step({})
        yield dict(game.observation(),you=0)


CONTEST = """免费冠军赛由 DeepSeek、千问、豆包、Grok、Claude、Kimi、GPT 免费、Gemini 免费八人同场，每项 16 组 × 8 局，共 640 局。只有冠军赛决定免费冠军。
嘉宾挑战赛另有订阅嘉宾 GPT、Gemini，两位嘉宾每场都参加，八位免费选手轮流出场，每场六位免费选手加两位嘉宾。每项 8 组 × 8 局，共 320 局，每位免费选手参加 240 局。免费与订阅席位分别独立开发、独立交卷，不共享代码或反馈。每人两阶段使用同一份封卷作品。
两榜独立，每局按名次计 10、7、5、4、3、2、1、0 分。冠军赛按总积分、挑战赛按场均积分排名，同分先比胜率、再比平均名次，仍相同则并列。五项等权，每组轮换全部出生位，正式种子保密。"""
UPDATE = """【EP01-S4 赛制更新】请继续原来的四轮流程，V1 已计入，不必重交。保留原物理、协议、训练场次和提交限制。正式比赛均为八人局，练习仍有五、六、八人局。以下内容替代 EP01-S3 的名单及正式赛制。
""" + CONTEST


def packet():
    rules = (FOLDER/"RULES.md").read_text(encoding="utf8")
    starter = (ROOT/"player_pack/starter/bot.py").read_text(encoding="utf8")
    state = next(examples())
    # A complete input, including the real per-seat physics fields.
    sample = json.dumps(state,ensure_ascii=False,separators=(",",":"))
    return [
        """【1/3 比赛任务】收到三段后再开始。若只收到部分，请仅回复“已收到”。

参加豆场 EP01-S4 免费 AI 冠军赛与嘉宾挑战赛。请独立设计尽可能强的单文件 Python 3.11+ 策略。经典、窄桥、抓人、薄冰、滚筒五项共用一份程序，须兼容五人、六人和八人练习，正式比赛均为八人局。禁止搜索、调用其他 AI 或查看对手程序，无须访问网站或自行运行裁判。

""" + CONTEST + """

共四次提交，前 3 轮收到真实反馈，V4 合规赛后封卷。可原样保留上一版本。每位选手的练习总量相同，均不计正式成绩。
V1 和 V4 各 35 场，包含 30 场固定六人对照和 5 场隐藏陪练。
V2 共 70 场，含 30 场固定对照、20 场隐藏陪练和 20 场自选。
V3 共 105 场，含 30 场固定对照、15 场隐藏陪练、40 场八人混战和 20 场自选。隐藏陪练与自选均为五人局。四轮的固定对照使用相同种子、陪练及出生位。
提交 V2、V3 时，在代码块外单独写两行训练申请。每行填玩法和四名不同的公开陪练，用竖线分隔。每组 10 场。玩法可填 classic、bridge、grab、ice、roller。也可以填写玩法和预设档位，例如 roller|困难。未申请时默认 roller|困难 和 grab|普通。档位表示训练内容，不保证胜率顺序。

""" + "\n".join(f"{level}　"+ "、".join(name for name,tier,_ in CATALOG.values() if tier==level) for level in PRESETS) + """

程序必须在 5 秒内输出握手，每条观察最多 50 毫秒回复一个动作，每行最多 4096 字节。程序运行在单进程、192 MiB 内存、15 秒进程 CPU 时间上限的隔离环境。源码最多 96 KiB。仅允许导入 math、json、sys、collections、itertools、functools、heapq、bisect、random、statistics、operator。按模板使用 sys.stdin，输出并刷新。禁止文件、网络、进程、系统时间、动态执行、反射、通配符导入、跨局记忆和按种子或身份硬编码答案。若使用随机性请自行用公开种子初始化。只在局内保存状态。""",
        "【2/3 物理与协议】\n本届轮换与积分按第 1 段。\n"+rules.split("精选原始回放")[0].strip().replace("四种陪练轮换席位","所有参赛程序轮换席位")+"""

补充坐标与类型
六角格按 [(q,r) for q in range(-5,6) for r in range(-5,6) if abs(q+r)<=5] 排序。平面砖中心 x=sqrt(3)*(q+r/2)，z=1.5*r，顶面 y=3.1*layer。滚筒 x 同上，角度 a=drumAngle+2*pi*r/11，R=1.5/(2*sin(pi/11))，y=R*cos(a)，z=R*sin(a)。dir 为 0..5 的整数，水平向量 (cos(-dir*pi/3),sin(-dir*pi/3)) 对应 (x,z)。tiles 的每层是字符串。expires 与 iceRemaining 的键为十进制字符串。players[you] 为自己。STAY 只含 type，其他动作只含 type、dir。""",
        """【3/3 真实输入与交卷】
下面是一帧练习观察。字段随局面变化。
"""+sample+"""

保留模板的启动和读写方式，替换策略，完整提交 bot.py。
"""+starter+"""
现在开始第一轮。仅用一个 Python 代码块给出完整文件，块外写战术名、核心设计和最担心的弱点。禁止省略代码或虚构实测结果。输出截断时请从断点续写。"""]


def measure(replay, uid):
    seat = replay["seats"].index(uid)
    result = next(p for p in replay["standings"] if p["seat"]==seat)
    counts, faults = Counter(), Counter()
    dive = None
    trail = []
    frames = replay["frames"]
    for f in frames[1:]:
        p = f["players"][seat]
        if result["out"] is not None and f["tick"]>result["out"]:
            break
        label = []
        broken = set()
        for e in f["events"]:
            kind = e["type"]
            if kind=="break":
                broken.add(e["tile"])
            if kind=="ice" and e["left"]==0:
                broken.add(91+e["index"])
            if kind=="collision" and seat in e["seats"]:
                pass
            elif kind=="grab" and e["target"]==seat:
                kind="caught"
            elif e.get("seat")!=seat:
                continue
            if kind=="dive":
                dive=p["layer"]
            if kind=="land" and dive is not None:
                if e["tile"]//91==dive:
                    counts["diveLand"]+=1
                dive=None
            if kind=="fault":
                faults[e["reason"]]+=1
            if kind in EVENTS:
                counts[kind]+=1
            desc = {**EVENTS,"out":"淘汰","plant":"尝试救步","land":"落地","fall":"跌落"}.get(kind)
            if desc:
                label.append(desc)
        if broken and not p["grounded"] and broken.intersection(frames[f["tick"]-1]["players"][seat]["support"]):
            counts["breakLoss"]+=1
            label.append(EVENTS["breakLoss"])
        if label:
            trail.append(f"F{f['tick']} {'、'.join(label)} ({p['x']:.2f},{p['y']:.2f},{p['z']:.2f})")
    return dict(id=replay["id"],mode=replay["mode"],seed=replay["seed"],seat=seat,
                rank=result["rank"],seconds=(result["out"] or replay["ticks"])/60,
                reason=result["reason"],counts=dict(counts),faults=dict(faults),trail=trail[-5:])


def totals(rows):
    n=len(rows)
    wins=sum(r["rank"]==1 for r in rows)
    return dict(games=n,wins=wins,average=round(sum(r["rank"] for r in rows)/n,2),
                seconds=round(sum(r["seconds"] for r in rows)/n,2),
                rate=round(100*wins/n,1))


def feedback(version, rows, plan=None):
    summary=totals(rows)
    counts, faults=Counter(), Counter()
    for r in rows:
        counts.update(r["counts"])
        faults.update(r["faults"])
    parts={k:totals(group) for k in TYPES if (group:=[r for r in rows if r.get("group","common")==k])}
    lines=[f"{FORMAT} 陪练赛 V{version}，已完成 {len(rows)} 局，剩余 {4-version} 次提交。",
           f"共 {summary['wins']} 胜，胜率 {summary['rate']}%，平均名次 {summary['average']}，平均存活 {summary['seconds']} 秒。"]
    for key,t in parts.items():
        lines.append(f"{TYPES[key]}　{t['wins']}/{t['games']} 胜，平均名次 {t['average']}。")
    chosen=[r for r in rows if r.get("group")=="choice"]
    for i,group in enumerate(plan or []):
        t=totals(chosen[10*i:10*i+10])
        names="、".join(CATALOG[k][0] for k in group["bots"])
        lines.append(f"专项 {i+1}　{MODES[group['mode']]} · {names}　{t['wins']}/{t['games']} 胜，平均名次 {t['average']}。")
    lines.append("跨版本比较请看固定对照，以下按玩法汇总含所有练习。")
    for mode,title in MODES.items():
        group=[r for r in rows if r["mode"]==mode]
        if group:
            t=totals(group)
            lines.append(f"{title}  {t['wins']}/{t['games']} 胜，平均名次 {t['average']}，存活 {t['seconds']} 秒。")
    def percent(hits,total):
        return f"{hits/total:.1%}" if total else "无样本"
    lines.extend([" / ".join(f"{title} {counts[k]}" for k,title in EVENTS.items()),
                  "同层落地率 "+percent(counts["diveLand"],counts["dive"])+"，按飞扑后首次落地计。"
                  "救稳率 "+percent(counts["recover"],counts["imbalance"])+"，按所有失衡次数计。"
                  "碎砖与离地同帧只表示同时出现。",
                  f"超时 {faults['timeout']+faults['timeout_limit']}，非法动作 {faults['invalid_action']}，进程异常 {faults['process_error']}，输出错误 {faults['invalid_json']}。"])
    failed=sorted((r for r in rows if r["reason"] not in ("tick_limit","survived")),
                  key=lambda r:(-r["rank"],r["seconds"]))
    seen=set()
    for r in failed:
        if r["mode"] in seen:
            continue
        seen.add(r["mode"])
        lines.append(f"{MODES[r['mode']]} {r['id']}，席位 {r['seat']+1}，裁判原因 {r['reason']}。末段事件 (x,y,z)")
        lines.extend(r["trail"])
        if len(seen)==3:
            break
    if version<4:
        lines.append(f"请独立分析实际反馈，提交 V{version+1}。使用一个 Python 代码块给出完整 bot.py，保留握手和协议。简述改动、战术名和剩余风险。可以保留原版，不要虚构结果。")
        if version in (1,2):
            for tier,preset in PRESETS.items():
                roster="、".join(f"{n}（{info}）" for n,t,info in CATALOG.values() if t==tier)
                names="、".join(CATALOG[k][0] for k in preset)
                lines.append(f"{tier}　{roster}。预设组合为{names}。")
            lines.append("另在代码块外写两行训练申请，每行一个玩法和四名不同的公开陪练，或一个档位。示例 roller|困难 和 grab|截岛豆|抢拍豆|漫步豆|先知豆。")
    else:
        lines.append("这是最终合规记录。提交已结束，请勿再修改策略。")
    return dict(**summary,parts=parts,counts=dict(counts),faults=dict(faults),text="\n".join(lines))


def verification_cases():
    yield from examples(5)
    yield from examples(6)
    yield from examples(8)


def interview(uid,stage,results):
    if stage=="before":
        return ("你的程序已经封卷。请预测自己在" +
                ("嘉宾挑战赛参考榜" if uid in GUEST else "八人冠军赛及嘉宾挑战赛参考榜") +
                "的名次，介绍战术名、最擅长的玩法、最担心的对手类型，" +
                ("你能领先另一位嘉宾吗？" if uid in GUEST else "你能同时领先两位嘉宾吗？") +
                "再用一句话发表赛前宣言。禁止修改代码。")
    lines=[f"{FORMAT} 已结束，以下为你的真实成绩。"]
    for phase,result in results.items():
        if uid not in PHASES[phase]["ids"]:
            continue
        lines.append(PHASES[phase]["label"])
        for key,rows in result["tables"].items():
            row=next(t for t in rows if t["id"]==uid)
            lines.append(f"{MODES.get(key,'总榜')} 第 {row['rank']} 名，{row['points']} 分，场均 {row['perGame']} 分，{row['wins']}/{row['games']} 胜。")
        clip=result.get("clips",{}).get(uid)
        if clip:
            events="、".join(f"F{m['tick']} {m['tag']}" for m in clip["marks"]) or "无"
            lines.append(f"靠后场次 {MODES[clip['mode']]} {clip['id']} 第 {clip['rank']} 名，"
                         f"F{clip['tick']} 结算原因 {clip['reason']}。邻近的全场事件包括 {events}，未必由你触发。")
    lines.append("哪项结果最意外？哪种战术最有效？最大的失误是什么？想向谁学习？若能重做会改什么？请给出赛后感言。不编造未见的对局，不再提交代码。")
    return "\n".join(lines)


if __name__=="__main__":
    (ROOT/"player_pack/EP01.txt").write_text("\n\n".join(packet())+"\n",encoding="utf8",newline="\n")
