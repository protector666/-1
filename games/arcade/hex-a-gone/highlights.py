def highlights(frames):
    marks = []
    last = {}
    for frame in frames[1:]:
        tick = frame["tick"]
        events = frame["events"]
        tags = []
        for kind, label in (("grab","短抓争砖"),("dive","飞扑抢砖")):
            if any(e["type"] == kind for e in events):
                tags.append(label)
        if any(e["type"]=="ice" and e["left"]==0 for e in events):
            tags.append("薄冰破裂")
        if any(e.get("reason")=="rotation" for e in events):
            tags.append("滚筒失足")
        if any(e["type"] == "fall" and e["from"] - e["to"] >= 2 for e in events):
            tags.append("高空连坠")
        if any(e["type"] == "jump" and e["gap"] for e in events):
            tags.append("极限跳板")
        if sum(e["type"] == "out" for e in events) >= 2:
            tags.append("同时淘汰")
        if tick == frames[-1]["tick"]:
            tags.append("终局定格")
        for tag in tags:
            if tick - last.get(tag, -100) >= 8:
                marks.append({"tick":tick,"tag":tag})
                last[tag] = tick
    return marks
