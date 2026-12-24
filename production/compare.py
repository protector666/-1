"""Encode the EP01 matched replay pair after running compare.mjs and Blender."""
import json
import subprocess
from pathlib import Path
import imageio_ffmpeg
from production.render import ART_CREDIT, ROOT, soundtrack

work = ROOT / ".cache/compare-v5"
fps = 30  # half-tick samples at 30 fps give 1/4 speed
panels = [json.loads((work / str(i) / "poses.json").read_text("utf8")) for i in range(2)]
n = len(panels[0]["frames"])
assert n == len(panels[1]["frames"])
end = n/fps + 2
lines = ["""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Panel,Microsoft YaHei,38,&H00FFFFFF,&H00FFFFFF,&H002D2130,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"""]


def time(t):
    cs = round(100*t)
    return f"0:00:{cs//100:02}.{cs%100:02}"


def text(a,b,x,y,size,label,tint="FFFFFF",align=5):
    bgr = tint[4:] + tint[2:4] + tint[:2]
    args = rf"{{\an{align}\pos({x},{y})\fs{size}\c&H{bgr}&}}"
    lines.append(f"Dialogue: 0,{time(a)},{time(b)},Panel,,0,0,0,,{args}{label}")


def banner(i, title, explanation):
    left = panels[0]["cuts"]
    a = left[i]["offset"]/fps
    b = left[i+1]["offset"]/fps if i < 2 else end
    text(a,b,40,40,40,title,align=4)
    text(a,b,1880,40,27,explanation,"C3CAE4",6)


banner(0,"01    窄桥第 004 场    /    救步后主动起跳","同轨迹 · 同时刻     /     陪练实赛     ×0.25")
banner(1,"02    滚筒第 003 场    /    追踪 04 号","同种子 4101 · 同席位     /     侧面剖视     ×0.25")
banner(2,"03    滚筒第 003 场    /    两场各自的终局","按结束帧对齐     /     淘汰高度  −4.30 m     ×0.25")
for i,panel in enumerate(panels):
    x = 476+968*i
    accent = ["FFB893","72F1CF"][i]
    text(0,end,x-433,106,32,["修改前     V4","修改后     V5"][i],accent,4)
    for j,cut in enumerate(panel["cuts"]):
        a = cut["offset"]/fps
        b = panel["cuts"][j+1]["offset"]/fps if j < 2 else end
        for tick in range(cut["start"],cut["end"]+1):
            offset=cut["offset"]+2*(tick-cut["start"])
            stop = b if tick==cut["end"] else (offset+2)/fps
            text(offset/fps,stop,x+430,106,29,f"F {tick:03}    /    {tick/60:.2f} s","C3CAE4",6)
            actors=panel["frames"][offset]["actors"]
            if j==2:
                leader,other = (5,4) if i else (3,6)
                status = "        ".join(f"{k+1:02} 号   {actors[k]['y']:+.2f} m" for k in [leader,other])
            else:
                subject = actors[3 if j else 0]
                feet = sum(id>=0 for id in subject["support"])
                desc = ["无支撑","单脚承重","双脚承重"][feet] if subject["visible"] else "已淘汰"
                status = f"{subject['seat']+1:02} 号      {desc}       高度  {subject['y']:+.2f} m"
            text(offset/fps,stop,x,1030,30,status,"C7CDE2")
    def notes(j, changes):
        cut=panel["cuts"][j]
        until=panel["cuts"][j+1]["offset"]/fps if j<2 else end
        for tick,msg in reversed(changes):
            start=(cut["offset"]+2*(tick-cut["start"]))/fps
            text(start,until,x,970,41,msg,accent)
            until=start
    notes(0,[(64,"跟随 01 号，看脚下的支撑"),(80,"伸脚踩住 204 号砖"),(89,"01 号发出起跳指令"),
             (100,"主动起跳，正在腾空" if i else "旧快讯误报「救步踩空」"),(134,"双脚落在同层 214 号砖")])
    if i:
        notes(1,[(120,"仅朝上的外表面提供支撑"),(155,"04 号滑出筒面，持续下坠"),(192,"04 号已越过淘汰线")])
        notes(2,[(162,"关注 05 与 06 号的高度"),(218,"05 号掉进筒内"),(244,"穿过内壁，无法借力"),(256,"05 号先过线，06 号夺冠")])
    else:
        notes(1,[(120,"内壁也能托住选手"),(165,"04 号在筒内落脚"),(190,"04 号借内壁再次起跳")])
        notes(2,[(307,"04 与 07 号争同一块砖"),(317,"相撞，04 号失去平衡"),(340,"04 号救步站稳"),
                 (355,"47 号砖破碎，两人失去支撑"),(401,"07 号先过线，04 号夺冠")])
(work/"pair.ass").write_text("\n".join(lines),encoding="utf-8-sig")
sounds=[{**s,"at":s["at"]*2} for s in panels[1]["sounds"]]
soundtrack({"fps":fps,"frames":range(n+fps*2),"sounds":sounds},work/"pair.wav")
vf=("[0:v]pad=1920:1080:0:138:color=0x171B32[bg];[bg][1:v]overlay=968:138,"
    "drawbox=x=0:y=135:w=952:h=3:color=0xFFB893:t=fill,"
    "drawbox=x=968:y=135:w=952:h=3:color=0x72F1CF:t=fill,"
    "tpad=stop_mode=clone:stop_duration=2,ass=pair.ass")
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error",
    *[s for i in range(2) for s in ["-framerate",str(fps),"-start_number","1","-i",f"{i}/frame-%04d.png"]],
    "-i","pair.wav","-filter_complex",vf,"-c:v","libx264","-crf","17","-pix_fmt","yuv420p",
    "-c:a","aac","-movflags","+faststart","-metadata","comment="+ART_CREDIT,
    ROOT/"web/public/films/v5-compare.mp4"],cwd=work,check=True)
