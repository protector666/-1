import {useLayoutEffect,useRef} from "react";
import type {Palette,Replay} from "../types";
import {drawSampled} from "../renderers/hexAGone";

export function FlatReplay({replay,time,focus,palette,auto}:{
  replay:Replay;time:number;focus:number;palette:Palette;auto:boolean;
}){
  const canvas=useRef<HTMLCanvasElement>(null);
  useLayoutEffect(()=>{
    const context=canvas.current?.getContext("2d");
    if(context)drawSampled(context,replay,time,focus,palette,auto);
  },[replay,time,focus,palette,auto]);
  return <canvas ref={canvas} width={960} height={540} aria-label="二维比赛回放"/>;
}
