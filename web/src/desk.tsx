/// <reference types="vite/client" />
import {useEffect, useMemo, useState} from "react";
import {createRoot} from "react-dom/client";
import {Stage} from "./Stage";
import {Bean,Icon} from "./Icons";
import type {Replay} from "./types";
import {athletes,deskPalette} from "./renderers/s4Cast";
import characterLicense from "../public/characters/LICENSE.txt?raw";
import "./style.css";
import "./desk.css";

import {flags,History,Interview,Results,Training,Programme} from "./competition";
import type {Conditions,League,Phase,Plan,Series} from "./competition";

type Draft={code:string;model:string;strategy:string;channel:string;notes:string;plan:Plan;request:string;conditions:Conditions};
const colors=["#66dcc2","#8fb5ff","#6ccbf8","#b3aec6","#b49afa","#64cfe1","#39be96","#9985ff","#ffba67","#ff9279"];
const portraitIds=Object.keys(athletes);
function Portrait({id,index,edition}:{id:string;index:number;edition:string}){
  const slot=portraitIds.indexOf(id);
  if(edition!=="EP01-S4" || slot<0)
    return <span className="chip" style={{background:colors[index]}}><Bean color={colors[index]}/></span>;
  return <span aria-hidden="true" className="chip s4-face"
    style={{backgroundPositionX:(slot*100/(portraitIds.length-1))+"%"}}/>;
}
let token="";
async function read(res:Response){
  if(!res.headers.get("content-type")?.includes("json"))throw Error("服务暂时不可用，请检查本地赛事台窗口。");
  const value=await res.json();
  if(!res.ok)throw Error(value.detail);
  return value;
}
async function run(action:string,body:object={}){
  return read(await fetch("/run",{method:"POST",headers:{"Content-Type":"application/json","X-Arena":token},
    body:JSON.stringify({action,...body})}));
}
function FinishLine(){
  return <svg className="islands" viewBox="0 0 315 105" aria-hidden="true">
    {[[43,54,1],[97,27,4],[153,55,5],[208,29,0],[262,55,6]].map(([x,y,i])=>
      <g key={x} transform={`translate(${x} ${y})`}>
        <path d="M-34 6v9l17 14h34l17-14V6" fill="#aa97f0"/>
        <path d="M-34 6l17-15h34L34 6 17 20h-34Z" fill="#e4dfff" stroke="#fff" strokeWidth="2"/>
        <ellipse rx="16" ry="4" cy="7" fill="#7861ba" opacity=".26"/>
        <g transform={`rotate(${i%2?12:-12})`}>
          <rect width="27" height="34" x="-14" y="-28" rx="13" fill={colors[i]}/>
          <rect x="-8" y="-22" width="19" height="14" rx="7" fill="#fff"/>
          <path d="M-2-17v4m7-4v4" strokeLinecap="round" stroke="#282642" strokeWidth="2.6"/>
          <path d="M-11-9l-7 5m29-6 7-6M-6 3v4M5 2v4" strokeWidth="6" stroke={colors[i]} strokeLinecap="round"/>
        </g>
      </g>)}
    <path d="M236 19V4h15v9h-15" stroke="#5843bf" strokeWidth="2" fill="#886bed"/>
  </svg>
}
function DeskPlayback({replay,league}:{replay:Replay;league:League}){
  const [tick,setTick]=useState(0);
  // MatchScene rebuilds its WebGL canvas when the palette identity changes.
  const palette=useMemo(()=>deskPalette(replay,league.edition,
    new URL("../public/characters/sol.glb",import.meta.url).href,
    new URL("../public/characters/qwen.glb",import.meta.url).href,{
      gemini:new URL("../public/characters/gemini_carbon.glb",import.meta.url).href,
      gemini_free:new URL("../public/characters/gemini_hydrogen.glb",import.meta.url).href,
    }),[replay,league.edition]);
  return <>
    <Stage replay={replay} palette={palette} onFrame={setTick}/>
    <div className="numbers">{replay.frames[Math.min(tick,replay.ticks)].players.map(x=>
      <span key={x.seat} className={!x.alive?"gone":""}>
        <b style={{borderColor:palette[x.bot].color}} className={palette[x.bot].tag==="特邀嘉宾"?"guest-seat":""}>
          {String(x.seat+1).padStart(2,"0")}
        </b>
        {palette[x.bot].name}{!league.players[x.bot]?"·陪练":league.edition!=="EP01-S1"&&league.guests.includes(x.bot)?"·嘉宾":""}{!x.alive?" 已淘汰":""}
      </span>)}</div>
  </>;
}
function App(){
  const [data,set]=useState<League>(),[pack,packSet]=useState<string[]>([]),[pane,go]=useState(0);
  const [uid,pick]=useState("deepseek"),[v,version]=useState(1),[part,split]=useState(0);
  const [drafts,save]=useState<Record<string,Draft>>({});
  const [busy,wait]=useState(""),[note,say]=useState(""),[error,warn]=useState("");
  const [phase,switchTo]=useState<Phase>("final"),[number,seek]=useState("");
  const [replay,load]=useState<Replay>(),[source,showSource]=useState("");
  const refresh=async()=>set(await read(await fetch("/state")));
  useEffect(()=>{
    fetch("/session").then(read).then(d=>{token=d.token;packSet(d.pack);set(d.state)}).catch(e=>warn(String(e)));
  },[]);
  useEffect(()=>{
    if(!data?.active && !data?.waiting)return;
    const id=setTimeout(()=>refresh().catch(()=>warn("服务连接中断。请重新打开本地赛事台。")),1400);
    return ()=>clearTimeout(id);
  },[data]);
  useEffect(()=>{
    if(!note)return;
    const t=setTimeout(()=>say(""),4500);
    return ()=>clearTimeout(t);
  },[note]);
  useEffect(()=>{
    if(!replay)return;
    const key=(e:KeyboardEvent)=>{if(e.key==="Escape")load(undefined)};
    window.addEventListener("keydown",key);
    return ()=>window.removeEventListener("keydown",key);
  },[replay]);
  if(!data)return <div className="desk empty">{error||"正在读取本机赛程…"}</div>;
  const d=data,players=Object.entries(d.players),p=d.players[uid];
  const early=d.earlyFinal?.[uid];
  const canSealEarly=early===v && p.versions.length===v;
  const rev=p.versions[v-1],prior=p.versions[v-2],report=rev?.report;
  const notice=!d.legacy&&v===1&&report?d.updateNotice:"";
  const original=report?.text??"";
  const feedback=notice&&!original.includes(notice)?notice+"\n\n"+original:original;
  const locked=players.filter(([,x])=>x.locked).length;
  const pending=players.filter(([,x])=>x.versions.some(r=>!r.report)).length;
  const expected=players.reduce((n,[,x])=>n+(x.sealedVersion??d.rounds.length),0);
  const total=players.reduce((n,[,x])=>n+x.versions.length,0);
  const active=d.active,working=!!active||!!d.waiting;
  const current=active?.id==="final"||active?.id==="showcase"?d[active.id]:active?d.players[active.id].versions[active.v-1]:null;
  const spec=d.phases[phase],scores=d[phase],guest=d.guests.includes(uid),optional=v===2||v===3;
  const s1=d.edition==="EP01-S1";
  const label=spec.label;
  const key=uid+v, draft=drafts[key]||{code:"",strategy:"",channel:guest?"订阅":"免费",model:prior?.model||"",
    notes:"",request:"",conditions:{thinking:"未显示",tools:"未显示",interrupted:"未显示"},plan:optional?d.defaultPlan:[]};
  const update=(values:Partial<Draft>)=>save({...drafts,[key]:{...draft,...values}});
  const select=(id:string,n:number)=>{
    pick(id);version(n);showSource("");seek("");say("");warn("");
  };
  async function task(title:string,fn:()=>Promise<void>){
    if(busy)return;
    wait(title);warn("");say("");
    try{await fn();await refresh()}catch(e){warn((e as Error).message)}finally{wait("")}
  }
  const command=(action:string,title:string,message:string)=>task(title,async()=>{
    const {request,...submission}=draft;
    await run(action,{uid,v,...(action==="submit"?submission:action==="check"?{code:draft.code}:{})});
    if(action==="submit")update({code:""});
    say(message);
  });
  const copy=async(text:string)=>{
    try{await navigator.clipboard.writeText(text);say("已复制到剪贴板");warn("")}
    catch{warn("剪贴板不可用，请选中文字后复制。")}
  };
  const packet=part?pack[part-1]:pack.join("\n\n")+"\n";
  const pages=d.legacy?["收卷存档","原始题包","正式赛"]:["收卷与练习","统一题包","正式赛","选手采访"];
  const heading=pages[pane];
  const no=!!busy;
  const view=(n:number)=>task("复算回放",async()=>{
    const r=await run("replay",{uid:pane===2?phase:uid,v,number:n}) as Replay;
    load(r);
  });
  const rounds=(a:Series)=><div className="clips">
    <h4>回看实赛</h4>
    <div className="tools">{a.picks?.map(item=><button key={item.mode} disabled={no}
      onClick={()=>view(+item.id.slice(-4))}><Icon name="play" size={12}/>{d.modes[item.mode]} · {+item.id.slice(-4)}</button>)}</div>
    <form onSubmit={e=>{e.preventDefault();view(+number)}}>
      <input type="number" aria-label="回放场次" min="1" max={a.total} required value={number}
        onChange={e=>seek(e.target.value)} placeholder={`1 – ${a.total}`}/>
      <button disabled={no}>按场次复算</button>
    </form>
  </div>;
  return <div className="desk">
    <div className="desk-nav"><div className="rack">
      <div className="wordmark"><span><Bean color="#b8fcdd"/></span>豆场 <small>赛事台</small></div>
      <div className="items">{pages.map((label,i)=>
        <button key={label} aria-current={pane===i?"page":undefined} onClick={()=>{go(i);seek("");warn("")}}>{label}</button>)}</div>
      <span className="local">本机私有</span>
    </div></div>
    <div className="rack">
      <div className="desk-intro">
        <div><h1>{heading}</h1><p>第一期　糖豆人踩方块　 /　{d.legacy?d.edition.slice(-2)+" 只读存档":"S4 八人免费组 + 两位嘉宾"}　 /　裁判 v{d.version}</p></div>
        <FinishLine/>
        <div className="intro-action">{pane===0&&!d.legacy?<><button className="primary" onClick={()=>copy(pack.join("\n\n")+"\n")}>复制开赛题包</button>
        <button onClick={()=>go(1)}>分段发送 <Icon name="right" size={14}/></button></>:<button onClick={()=>go(0)}>回到收卷台</button>}</div>
      </div>
      {working&&<div className="job"><strong>{active?.id==="final"||active?.id==="showcase"?d.phases[active.id].label:active?d.players[active.id].name+" · V"+active.v:"排队中"}</strong>
        <progress max={current?.total||1} value={current?.done||0}/><span>{current?.done||0} / {current?.total||0} 场　另有 {d.waiting} 组等待</span>
        <button onClick={()=>command("pause","暂停","本场结束后暂停，已完成场次保留")}>赛后暂停</button></div>}
      {(error||d.error)&&<div className="issue" role="alert">{error||d.error}</div>}
      {(busy||note)&&<div role="status" className="toast">{busy?busy+"…":note}</div>}
      {pane===0&&<div className="bench">
        <div>
          <section className="sheet">
            <div className="sheet-head"><h2>选手进度</h2><span>已交 {total} / {expected} 份</span></div>
            <div className="line guide-row"><b>参赛选手</b>{d.rounds.map((n,i)=><span key={i}>V{i+1}<small>{n} 场</small></span>)}</div>
            {players.map(([id,x],i)=><div key={id}>
              {!d.legacy&&(i===0||id===d.guests[0])&&<div className="section-title">{i===0?"免费组 · 争夺冠军":"订阅嘉宾 · 仅参加挑战赛"}</div>}
              <div className={"line"+(id===uid?" picked":"")}>
              <button className="who" disabled={no} onClick={()=>select(id,x.sealedVersion??(d.earlyFinal?.[id]===x.versions.length?x.versions.length:Math.min(4,x.versions.length+(x.versions.at(-1)?.report||!x.versions.length?1:0))))}>
                <Portrait id={id} index={i} edition={d.edition}/>{x.name}{x.locked&&<small>封</small>}</button>
              {d.rounds.map((_,j)=>{
                const r=x.versions[j],selected=id===uid&&j+1===v;
                if(x.sealedVersion && j>=x.sealedVersion)return <span key={j} style={{textAlign:"center"}} title="已按早期版本封卷">—</span>;
                const valid=d.legacy?!!r:j===0||!!x.versions[j-1]?.report;
                const state=r?.report?"已测试":r?"待完成":valid?"可交卷":"未开放";
                return <button key={j} aria-label={x.name+" V"+(j+1)+" "+state}
                  className="spot" disabled={!valid||no||(x.locked&&!r)} aria-pressed={selected} onClick={()=>select(id,j+1)}>
                  <span className={r?.report?"tested":r?"waiting":valid?"next":""}>
                    {r?.report?"✓":r?Math.floor(100*r.done/r.total)+"%":valid?"+":"·"}</span></button>
              })}
            </div></div>)}
            {!d.legacy&&<div className="sheet-end"><small>绿色已测　橙色待测　＋ 可交卷</small>
              <button disabled={!pending||working||no} onClick={()=>command("all","安排练习","已加入练习队列")}>全部测试 ({pending})</button></div>}
          </section>
          {!d.legacy&&<>
            <p className="hint">每轮含 30 场六人固定对照。V2、V3 各可选 20 场专项，V3 另有 40 场八人混战。练习只与陪练交手，成绩不进两榜。</p>
            <details className="sheet coaches"><summary>陪练手册 · 15 位公开，2 位隐藏</summary>
              {Object.keys(d.presets).map(tier=><div key={tier}><strong>{tier}</strong>
                {Object.values(d.catalog).filter(([,level])=>tier===level).map(([name,,info])=>
                  <p key={name}>{name}　{info}</p>)}</div>)}
              <p>档位按训练内容分组。预设会补足四名对手，同一档在不同玩法的表现会变化。</p>
              {Object.keys(d.revealed).length?Object.entries(d.revealed).map(([id,info])=>
                <p key={id}>{id==="mask_a"?"神秘甲":"神秘乙"}　{info}</p>):<p>八人挑战赛结束后揭晓隐藏陪练战术。</p>}
            </details>
            <details className="sheet coaches"><summary>角色形象与授权</summary>
              <p>角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫。</p>
              <p>新形象参考自小叶子XIYZ 的设计，由节目组制作。
                <a href="https://github.com/chen-006/meow-ai-arena" target="_blank" rel="noreferrer">meow-ai-arena 原项目</a></p>
              <p>本站沿用六个随附模型。其余四席与陪练使用本站设计的体素赛服。造型仅供识别。</p>
              <pre className="character-license">{characterLicense}</pre>
            </details>
          </>}
        </div>
        <section className="sheet entry">
          <div className="sheet-head"><h2>{p.name} <em>V{v}</em></h2>
            <span>{p.locked?"已封卷":report?"测试已完成":rev?"已交卷":"等待交卷"}　·　{d.rounds[v-1]} 场</span></div>
          {!rev&&d.legacy?<div className="work">此版本没有交卷记录。</div>:!rev?<div className="work">
            <div className="fields">
              <label>实际模型或界面名称<input placeholder="如未显示版本，填“自动选择”" maxLength={80} value={draft.model}
                onChange={e=>update({model:e.target.value})}/></label>
              <label>参赛身份<input readOnly value={guest?"订阅嘉宾":"免费选手"}/></label>
            </div>
            <label>参赛程序 <small>bot.py</small>
              <textarea className="program" value={draft.code} onChange={e=>update({code:e.target.value})}
                spellCheck="false" placeholder="粘贴模型的完整回复或 Python 代码。&#10;会自动提取单个代码块，不需要手动建文件。"/>
            </label>
            <label>战术名与说明 <small>选填</small>
              <textarea value={draft.strategy} maxLength={1200} onChange={e=>update({strategy:e.target.value})}
                placeholder="记录模型的策略、改动和自评弱点"/></label>
            <div className="conditions">
              {(Object.keys(flags) as (keyof Conditions)[]).map(k=><label key={k}>{flags[k]}
                <select value={draft.conditions[k]} onChange={e=>update({conditions:{...draft.conditions,[k]:e.target.value}})}>
                  <option>未显示</option><option>是</option><option>否</option>
                </select></label>)}
            </div>
            <label>开发记录 <small>选填</small><input value={draft.notes} maxLength={500}
              placeholder="界面、格式修复次数或其他补充说明，仅本机保留" onChange={e=>update({notes:e.target.value})}/></label>
            {optional&&<Training key={key} d={d} plan={draft.plan} request={draft.request} set={request=>update({request})} change={plan=>update({plan})} disabled={no}
              parse={text=>task("核对申请",async()=>{
                update({plan:(await run("parse",{text})).plan,request:""});say("已填入两组申请，请核对后交卷")
              })}/>}
            <p>{draft.request.trim()?"请先点击「填入申请」或清空申请，再核对组合并交卷。":"检查不占用轮次。确认交卷后该版代码将只读。"}</p>
            <div className="tools">
              {prior&&<button disabled={no} onClick={()=>task("读取上版",async()=>update({code:(await run("source",{uid,v:v-1})).source,strategy:prior.strategy}))}>沿用上一版</button>}
              <button disabled={!draft.code.trim()||no} onClick={()=>command("check","隔离检查","五人、六人、八人各五项的握手和首条决策均通过")}>检查代码</button>
              <button className="primary" disabled={no||!!draft.request.trim()||!draft.code.trim()||!draft.model.trim()}
                onClick={()=>{if(confirm(`确认提交 ${p.name} V${v}？通过检查后将锁定这一版。`))command("submit","检查并保存","已交卷，可开始练习赛")}}>检查并交卷</button>
            </div>
          </div>:<div className="work">
            {notice&&<div className="bio">
              <p>{rev.importedFrom&&`已沿用 ${rev.importedFrom} 的 V1 和全部 ${rev.done} 场练习。`}「复制反馈」已包含最新赛制、该选手的 V1 战报和 V2 提交要求。</p>
              <button onClick={()=>copy(notice)}>只复制赛制更新</button>
            </div>}
            {(canSealEarly||p.sealedVersion===early&&early)&&<p>{p.name} 因额度限制使用 V{early} 原码参赛，未补测的轮次不计为已完成。</p>}
            <p>{rev.model}　 /　{rev.channel}　 /　摘要 {rev.hash.slice(0,12)}</p>
            {rev.conditions&&<p>深度思考 · {rev.conditions.thinking}　额外工具 · {rev.conditions.tools}　额度中断 · {rev.conditions.interrupted}</p>}
            {rev.notes&&<p>{rev.notes}</p>}
            {rev.plan?.map(({mode,bots},i)=><p key={i}>专项 {i+1}　{d.modes[mode]} · {bots.map(id=>d.catalog[id][0]).join("、")}</p>)}
            {rev.strategy&&<p className="bio">{rev.strategy}</p>}
            <div className="tools">
              <button disabled={no} onClick={()=>task("读取代码",async()=>showSource(source?"":(await run("source",{uid,v})).source))}>{source?"收起代码":"查看代码"}</button>
              {!d.legacy&&!report&&<button className="primary" disabled={working||no} onClick={()=>command("practice","安排练习","已提交到本机裁判")}>{rev.done?"继续测试":"开始测试"}　{rev.done}/{rev.total}</button>}
              {!d.legacy&&report&&v<4&&!p.locked&&!canSealEarly&&<button className="primary" onClick={()=>copy(feedback)}>复制反馈给 {p.name}</button>}
              {!d.legacy&&report&&v<4&&!p.locked&&!canSealEarly&&<button onClick={()=>select(uid,v+1)}>进入 V{v+1}</button>}
              {!d.legacy&&report&&canSealEarly&&!p.locked&&<button className="primary" disabled={no||working}
                onClick={()=>{if(confirm(p.name+" 将使用 V"+v+" 原码参加两阶段比赛，不再补交后续版本。封卷后不能撤回。"))command("freeze","核对摘要","已封存 V"+v)}}>
                以 V{v} 参赛并封卷</button>}
              {!d.legacy&&report&&v===4&&!p.locked&&<button className="primary" disabled={no}
                onClick={()=>{if(confirm("封卷后不能撤回。请确认模型、测试报告和代码。"))command("freeze","核对摘要","已封卷")}}>确认封卷</button>}
            </div>
            {source&&<pre>{source}</pre>}
            {!d.legacy&&!report&&<p>测试会自动轮换出生位。可切换至其他选手，查看已完成的报告。</p>}
            {report&&<>
              <History p={p} v={v} select={n=>select(uid,n)}/>
              <details open><summary>{notice?"赛制更新、V1 战报与 V2 提交要求":v===4?"最终合规记录":"原始反馈与下一轮指令"}</summary><pre>{feedback}</pre></details>
              {rounds(rev)}
            </>}
          </div>}
        </section>
      </div>}
      {pane===1&&<section className="sheet work packet">
        <h2>{d.legacy?"原始题包 · "+d.edition:"给每个新参赛对话发送相同题包"}</h2>
        {!d.legacy&&<p>十个席位各用独立对话。GPT 免费、Gemini 免费使用免费账号，GPT、Gemini 嘉宾保持原订阅账号。已完成 V1 的选手直接复制反馈继续 V2。</p>}
        <p>支持附件时下载 TXT。文字过长时依次粘贴三段，等对方收到最后一段再开始。保留各自的原会话，下一轮只发送该选手的反馈。</p>
        <div className="tools">{["完整题包","1 比赛任务","2 物理与协议","3 样例与交卷"].map((label,i)=>
          <button key={i} aria-pressed={part===i} onClick={()=>split(i)}>{label}</button>)}
          <button className="primary" onClick={()=>copy(packet)}>{part?"复制本段":"复制全文"}</button>
          <a href={"data:text/plain;charset=utf-8,"+encodeURIComponent(pack.join("\n\n")+"\n")} download={d.legacy?d.edition+".txt":"EP01.txt"}>下载 TXT</a>
        </div>
        <pre>{packet}</pre>
        <p>题包 SHA-256　{d.task}</p>
      </section>}
      {pane===2&&<section className="sheet work finals">
        {!s1&&<div className="tools phase-tabs">
          {(["final","showcase"] as const).map(key=><button key={key} aria-pressed={key===phase}
            onClick={()=>{switchTo(key);seek("");warn("")}}>{d.phases[key].label} · {d.phases[key].total} 场</button>)}
        </div>}
        <h2>{label}　<em>{d.legacy?"只读":phase==="final"?"免费冠军榜" :"挑战赛参考榜"}</em></h2>
        {!d.legacy&&<>
          <p>{phase==="final"?"八位免费选手同场，按总积分决定冠军。":"每组两位订阅嘉宾与六位免费选手同场。每位嘉宾出场 320 次，每位免费选手 240 次，按场均积分排参考榜。挑战赛不改变免费冠军。"}
            每项 {spec.blocks} 组 × {spec.seats} 席轮换，五项共 {spec.total} 场。按名次计 {spec.points.join("、")} 分，同分依次比胜率、平均排名，仍相同并列。</p>
          <div className="locks">{spec.ids.map(id=><button key={id} onClick={()=>{select(id,d.players[id].versions.length||1);go(0)}}>
            <Portrait id={id} index={players.findIndex(([k])=>k===id)} edition={d.edition}/>{d.players[id].name}
            <small>{d.guests.includes(id)?"嘉宾 · ":"免费 · "}{d.players[id].locked?"已封卷 V"+(d.players[id].sealedVersion??4):"待封卷"}</small></button>)}</div>
        </>}
        {d.showcase?.tables&&<Programme d={d}/>}
        {scores?.tables?<><Results key={phase} d={d} phase={phase}/>{rounds(scores)}</>:d.legacy?<p>暂无正式赛成绩</p>:<>
          <p>已封卷 {locked} / {players.length}。全员封卷后先打免费冠军赛，再打嘉宾挑战赛。首次开赛时锁定赛前预测。</p>
          <button className="primary" disabled={working||no||locked!==players.length||(phase==="showcase"&&!d.final?.tables)}
            onClick={()=>{if(confirm((scores?"继续":"启动")+label+"？将核对封卷并使用固定赛程。"))command(phase,"核对封卷","已安排"+label)}}>
            {scores?"继续"+label+" · "+scores.done+"/"+scores.total:"启动"+label}</button>
        </>}
      </section>}
      {pane===3&&<Interview d={d} busy={no} action={(id,stage,text)=>task(text?"保存回答":"生成提问",async()=>{
        const r=await run("interview",{uid:id,stage,text});
        if(text)say("已保存采访原文");else await copy(r.prompt);
      })}/>}
    </div>
    {replay&&<div className="desk-modal" role="dialog" aria-label="回看实赛"><div>
      <div className="desk-close"><span>{d.modes[replay.mode||""]}　{replay.id}　·　{pane===2?label:"陪练赛"}</span>
        <button onClick={()=>load(undefined)}>关闭回放</button></div>
      <DeskPlayback replay={replay} league={d}/>
    </div></div>}
  </div>
}
createRoot(document.getElementById("root")!).render(<App/>);
