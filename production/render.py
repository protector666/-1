"""Bake game time once, render in Blender EEVEE, then mix procedural match sounds."""
import argparse
import array
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import wave
import gzip
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ART_CREDIT="角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫。https://github.com/chen-006/meow-ai-arena · MIT"


def film_metadata(match_id):
    return ["-metadata",f"title=豆场 EP01 · 第 {int(match_id.split('-')[-1]):03} 场",
            "-metadata",f"comment={ART_CREDIT}"]


def soundtrack(timeline, target):
    rate=44100
    samples=array.array("f",[0]) * math.ceil(len(timeline["frames"])/timeline["fps"]*rate)
    rng=random.Random(57)
    for cue in timeline["sounds"]:
        start=int(rate*cue["at"])
        hz,end,duration,noise={"jump":(360,790,.16,.035),"fall":(530,90,.38,.06),
                              "crack":(640,210,.09,.65),"grab":(180,270,.12,.08),
                              "step":(160,76,.07,.13),"land":(185,65,.1,.15)}[cue["sound"]]
        count=int(rate*duration)
        for i in range(min(count,len(samples)-start)):
            t=i/rate
            phase=2*math.pi*(hz*t+(end-hz)*t*t/(2*duration))
            envelope=min(1,i/130)*math.exp(-4*i/count)
            samples[start+i]+=.28*envelope*((1-noise)*math.sin(phase)+noise*rng.uniform(-1,1))
    with wave.open(str(target),"wb") as wav:
        wav.setparams((1,2,rate,0,"NONE",""))
        wav.writeframes(array.array("h",(round(32767*max(-1,min(1,n))) for n in samples)).tobytes())


def captions(timeline,target):
    def timestamp(seconds):
        centis=round(seconds*100)
        return f"{centis//360000}:{centis//6000%60:02}:{centis//100%60:02}.{centis%100:02}"
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Header,Microsoft YaHei,36,&H00FFFFFF,&H00FFFFFF,&H00483933,&H90483933,-1,0,0,0,100,100,1,0,3,7,0,7,68,70,54,1
Style: Caption,Microsoft YaHei,37,&H00FFFFFF,&H00FFFFFF,&H00463834,&H90463834,0,0,0,0,100,100,1,0,3,6,0,1,68,70,54,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    lines=[header]
    for shot in timeline["titles"]:
        times=timestamp(shot["start"])+","+timestamp(shot["end"])
        number=timeline["match"].split("-")[-1].lstrip("0")
        if not shot.get("overlay"):
            edition=timeline.get("edition","")
            lines.append(f"Dialogue: 0,{times},Header,,0,0,0,,豆场   /   EP01    第 {number} 场    {edition}")
        if shot["caption"]:
            lines.append(f"Dialogue: 0,{times},Caption,,0,0,0,,{shot['title']}    {shot['caption']}")
    target.write_text("\n".join(lines),encoding="utf-8-sig")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("replay",type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--showcase",action="store_true",help="初届 057 场双镜头样片")
    p.add_argument("--blender",default=os.environ.get("BLENDER") or shutil.which("blender"))
    p.add_argument("--ffmpeg",default=shutil.which("ffmpeg"))
    args=p.parse_args()
    if not args.blender:
        p.error("请提供 Blender 4.5 LTS 的 --blender 路径")
    if not args.ffmpeg:
        try:
            import imageio_ffmpeg
            args.ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            p.error("需要 FFmpeg 或 pip install imageio-ffmpeg")
    movie=args.output.resolve();movie.parent.mkdir(parents=True,exist_ok=True)
    files=[args.replay,Path(__file__),ROOT/"production/bake.mjs",ROOT/"production/blender_scene.py",
           ROOT/"web/src/renderers/timeline.mjs",ROOT/"web/src/renderers/commentary.mjs",*sorted((ROOT/"web/public/characters").glob("*.glb"))]
    if args.replay.name.endswith(".gz"):
        with gzip.open(args.replay, "rt", encoding="utf8") as stream:
            identities=json.load(stream).get("characters")
        if identities:
            files.extend(sorted((args.replay.parent.parent/"models").glob("*.glb")))
    cachekey=hashlib.sha256(b"".join(f.read_bytes() for f in files)+str(args.showcase).encode()).hexdigest()[:14]
    work=ROOT/".cache"/"movie"/cachekey;work.mkdir(parents=True,exist_ok=True)
    bake=work/"poses.json"
    subprocess.run(["node",ROOT/"production/bake.mjs",args.replay,bake,"showcase" if args.showcase else "full"],check=True)
    timeline=json.loads(bake.read_text(encoding="utf-8"))
    soundtrack(timeline,work/"effects.wav")
    captions(timeline,work/"broadcast.ass")
    subprocess.run([args.blender,"-b","--factory-startup","--python-exit-code","1","-P",ROOT/"production/blender_scene.py","--",bake,work],check=True)
    temp=work/"encoded.mp4"
    subprocess.run([args.ffmpeg,"-hide_banner","-loglevel","error","-y","-framerate",str(timeline["fps"]),"-start_number","1",
                    "-i",str(work/"frame-%04d.png"),"-i",str(work/"effects.wav"),"-vf","ass=broadcast.ass","-c:v","libx264","-crf","18",
                    "-pix_fmt","yuv420p","-c:a","aac",*film_metadata(timeline["match"]),
                    "-movflags","+faststart","-shortest",str(temp)],check=True,cwd=work)
    shutil.copyfile(temp,movie)
    print(movie)


if __name__=="__main__":
    main()
