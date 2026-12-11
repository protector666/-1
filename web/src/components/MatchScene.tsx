import {useEffect,useLayoutEffect,useRef,useState} from "react";
import type {Palette,Replay} from "../types";
import type {stadium} from "../renderers/stadium";
import {FlatReplay} from "./FlatReplay";

export function MatchScene({replay,palette,time,layer,camera,onFallback}:{
  replay:Replay;palette:Palette;time:number;layer:number;camera:string;onFallback:(value:boolean)=>void;
}){
  const host=useRef<HTMLDivElement>(null);
  const stage=useRef<ReturnType<typeof stadium>|null>(null);
  const current=useRef({time,layer,camera});
  const [error,setError]=useState("");
  useLayoutEffect(()=>{
    current.current={time,layer,camera};
    stage.current?.update(time,layer,camera==="director");
  },[time,layer,camera]);
  useEffect(()=>stage.current?.setFree(camera==="free"),[camera]);
  useEffect(()=>{
    if(!host.current)return;
    const canvas=document.createElement("canvas");
    canvas.className="world-view";
    canvas.setAttribute("aria-label","三维体素赛场");
    host.current.append(canvas);
    let active=true;
    setError("");onFallback(false);
    function fallback(reason:string){
      if(active){setError(reason);onFallback(true);}
    }
    function contextLost(){fallback("三维画面已中断，正在播放二维回放。");}
    canvas.addEventListener("webglcontextlost",contextLost);
    import("../renderers/stadium").then(({stadium})=>{
      if(!active)return;
      stage.current=stadium(canvas,replay,palette,fallback);
      const {time,layer,camera}=current.current;
      stage.current.setFree(camera==="free");
      stage.current.update(time,layer,camera==="director");
    }).catch(()=>fallback("当前环境无法启用 WebGL，已切换到二维回放。"));
    return ()=>{
      active=false;canvas.removeEventListener("webglcontextlost",contextLost);
      stage.current?.dispose();stage.current=null;canvas.remove();
    };
  },[replay,palette,onFallback]);
  return <><div className="scene-host" ref={host} hidden={!!error}/>{error&&<>
    <FlatReplay replay={replay} time={time} focus={layer} palette={palette} auto={camera==="director"}/>
    <small className="render-status">{error}</small>
  </>}</>;
}
