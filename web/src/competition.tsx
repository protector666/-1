import {useRef,useState} from "react";

export type Plan={mode:string;bots:string[]}[];
export type Phase="final"|"showcase";
export const flags={thinking:"深度思考",tools:"额外工具",interrupted:"额度中断"};
export type Conditions=Record<keyof typeof flags,string>;
type Stats={games:number;wins:number;average:number;seconds:number;rate:number};
export type Series={done:number;total:number;picks?:{mode:string;id:string}[]};
type Revision=Series & {v:number;model:string;strategy:string;channel:string;hash:string;
  importedFrom?:string;notes?:string;plan?:Plan;conditions?:Conditions;report?:Stats & {parts?:Record<string,Stats>;text:string}};
type Player={name:string;locked:boolean;sealedVersion?:number;versions:Revision[];before?:string;after?:string};
type Rank={id:string;points:number;perGame?:number;average:number;rank:number;wins:number;games:number};
type Duel={games:number;ahead:Record<string,Record<string,number>>;both:Record<string,number>;freeSweep:number;freeWin:number};
type Scores=Series & {tables?:Record<string,Rank[]>;faults?:Record<string,number>;duels?:Record<string,Duel>};
export type League={earlyFinal?:Record<string,number>;players:Record<string,Player>;version:string;edition:string;updateNotice:string;task:string;rounds:number[];
  final:Scores|null;showcase?:Scores|null;legacy:boolean;guests:string[];
  phases:Record<Phase,{label:string;ids:string[];seats:number;blocks:number;points:number[];total:number}>;
  catalog:Record<string,[string,string,string]>;presets:Record<string,string[]>;defaultPlan:Plan;
  revealed:Record<string,string>;modes:Record<string,string>;active:null|{id:string;v:number};waiting:number;error:string};

export function Training({d,plan,change,parse,disabled,request,set}:{d:League;plan:Plan;change:(plan:Plan)=>void;
  parse:(value:string)=>void;disabled:boolean;request:string;set:(value:string)=>void}){
  const presets=Object.entries(d.presets);
  return <section className="training">
    <h4>自选专项　2 组 × 10 场</h4>
    <p>可用选手的两行申请填表，或直接选择。未申请时保留默认组合。档位代表训练内容，胜率随玩法变化。</p>
    <textarea aria-label="训练申请" value={request} maxLength={2000} placeholder={"roller|困难\ngrab|截岛豆|抢拍豆|漫步豆|先知豆"}
      onChange={e=>set(e.target.value)}/>
    <div className="tools">
      <button disabled={disabled} onClick={()=>{change(d.defaultPlan);set("")}}>恢复默认</button>
      <button disabled={disabled||!request.trim()} onClick={()=>parse(request)}>填入申请</button>
    </div>
    {plan.map(({mode,bots},i)=>{
      const update=(values:Partial<Plan[number]>)=>change(plan.map((g,j)=>i===j?{...g,...values}:g));
      const level=presets.find(([,ids])=>ids.every(id=>bots.includes(id)))?.[0]||"";
      return <fieldset key={i}><legend>第 {i+1} 组</legend>
        <div className="pair">
          <label>玩法<select value={mode} onChange={e=>update({mode:e.target.value})}>
            {Object.entries(d.modes).map(([id,name])=><option value={id} key={id}>{name}</option>)}</select></label>
          <label>陪练组合<select value={level} onChange={e=>update({bots:d.presets[e.target.value]})}>
            <option disabled value="">手选组合</option>
            {presets.map(([key])=><option key={key} value={key}>{key}预设</option>)}</select></label>
          {bots.map((id,j)=><select key={j} aria-label={`第 ${i+1} 组陪练 ${j+1}`} value={id}
            onChange={e=>update({bots:bots.map((item,k)=>j===k?e.target.value:item)})}>
            {presets.map(([group])=><optgroup label={group} key={group}>
              {Object.entries(d.catalog).filter(([,a])=>a[1]===group).map(([key,[name,,info]])=>
                <option key={key} value={key} disabled={id!==key&&bots.includes(key)}>{name} · {info}</option>)}
            </optgroup>)}
          </select>)}
        </div>
      </fieldset>
    })}
  </section>
}

export function History({p,v,select}:{p:Player;v:number;select:(v:number)=>void}){
  const fixed=p.versions[0]?.report?.parts?.common;
  const last=p.versions[3]?.report?.parts?.common;
  const diff=(n:number)=>(n>0?"+":"")+Number(n.toFixed(2));
  return <>
    <h4>{fixed?"版本进步 · 固定 "+fixed.games+" 场":"版本表现"}</h4>
    <div className="history">{p.versions.map(r=>{
      const result=r.report?.parts?.common||r.report;
      return result&&<button key={r.v} onClick={()=>select(r.v)} aria-pressed={r.v===v}>
        <b>V{r.v}</b><span><i style={{width:result.rate+"%"}}/></span>
        {result.wins}/{result.games} 胜<small>均排 {result.average}</small></button>
    })}</div>
    {fixed&&<p>每版前 {fixed.games} 场的玩法、种子、陪练和席位相同。平均名次越小越好。
      {last&&<> V4 对比 V1，胜场 {diff(last.wins-fixed.wins)}，平均名次 {diff(last.average-fixed.average)}，存活时间 {diff(last.seconds-fixed.seconds)} 秒。</>}</p>}
  </>
}

function Comparisons({d,duel}:{d:League;duel:Duel}){
  const ids=d.phases.showcase.ids;
  const name=(id:string)=>d.players[id].name+(d.guests.includes(id)?"（嘉宾）":"");
  const vs=(a:string,b:string)=>duel.ahead[a][b];
  const meetings=(x:string,y:string)=>vs(x,y)+vs(y,x);
  const rate=(x:string,y:string)=>meetings(x,y)?(100*vs(x,y)/meetings(x,y)).toFixed(2)+"%":"—";
  const [a,b]=d.guests;
  const champions=d.final!.tables!.all.filter(r=>r.rank===1);
  return <section className="comparisons">
    <h2>同场领先率 <em>{duel.games} 场</em></h2>
    <p>每行选手比各列对手排名更高的比例。下方数字为领先场次 / 实际同场次数，轮空不计入。</p>
    <div className="scroll-table">
      <table><thead><tr><th>行领先列</th>{ids.map(id=><th key={id}>{name(id)}</th>)}<th>同时领先两位嘉宾</th></tr></thead>
        <tbody>{ids.map(id=><tr key={id}><th>{name(id)}</th>
          {ids.map(other=>id===other?<td key={other}>—</td>:
            <td key={other} style={{background:vs(id,other)>vs(other,id)?"#def7ef":"#f4f2fe"}}>
              <b>{rate(id,other)}</b><small>{vs(id,other)} / {meetings(id,other)}</small></td>)}
          <td>{duel.both[id]===undefined?"—":duel.both[id]+" / "+meetings(id,a)}</td>
        </tr>)}</tbody>
      </table>
    </div>
    <div className="facts">
      <div><b>免费组选手</b><p>夺冠 {duel.freeWin} 场　包揽前三 {duel.freeSweep} 场</p></div>
      <div><b>嘉宾对决</b><p>{name(a)} {vs(a,b)} 比 {vs(b,a)} {name(b)}　{rate(a,b)} / {rate(b,a)}</p></div>
      {champions.map(r=><div key={r.id}><b>免费冠军 · {name(r.id)}</b>
        <p>领先 {name(a)} {rate(r.id,a)}　领先 {name(b)} {rate(r.id,b)}</p></div>)}
    </div>
  </section>
}

export function Results({d,phase}:{d:League;phase:Phase}){
  const [board,mode]=useState("all");
  const scores=d[phase];
  if(!scores?.tables)return null;
  const tables=scores.tables;
  const byRate=d.phases[phase].seats<d.phases[phase].ids.length;
  return <>
    <div className="tools">{Object.entries({all:"总积分",...d.modes}).map(([key,label])=>
      <button key={key} aria-pressed={board===key} onClick={()=>mode(key)}>{label}</button>)}</div>
    <div className="scroll-table"><table><thead><tr>{["排名","选手",byRate?"场均积分":"总积分","出场","冠军次数","胜率","平均排名"].map(x=><th key={x}>{x}</th>)}</tr></thead>
      <tbody>{tables[board].map(r=><tr key={r.id}><td>{r.rank}</td><td>{d.players[r.id].name}
        {d.edition!=="EP01-S1"&&d.guests.includes(r.id)&&<em>嘉宾</em>}</td><td>{byRate?r.perGame:r.points}</td><td>{r.games}</td><td>{r.wins}</td><td>{r.games?(100*r.wins/r.games).toFixed(1)+"%":"—"}</td><td>{r.average}</td></tr>)}</tbody></table>
    </div>
    {board==="all"&&<div className="facts">{Object.entries(d.modes).map(([id,label])=>
      <div key={id}><small>{label}第一</small><br/><b>{tables[id].filter(r=>r.rank===1).map(r=>d.players[r.id].name).join("、")}</b></div>)}</div>}
    {scores.duels&&<Comparisons d={d} duel={scores.duels[board]}/>}
    <p>本阶段程序故障　{Object.entries(scores.faults||{}).map(([k,n])=>k+" "+n).join(" / ")||"无"}</p>
  </>
}

export function Interview({d,action,busy}:{d:League;busy:boolean;
  action:(uid:string,stage:string,text?:string)=>void}){
  const [uid,choose]=useState("deepseek"),[stage,select]=useState<"before"|"after">("before");
  const [draft,edit]=useState<Record<string,string>>({});
  const p=d.players[uid],key=uid+stage;
  const text=draft[key]??p[stage]??"";
  const message=!p.locked?"先核对并封存该选手的参赛版本。":stage==="before"?
    (d.final?"免费冠军赛已开始，赛前预测已锁定。":""):(d.showcase?.tables?"":"待挑战赛结束后再采访。");
  return <section className="sheet work packet">
    <h2>选手采访</h2>
    <p>用原对话收集预测与感言，采访自愿参加。赛前预测在冠军赛开赛时锁定，赛后提问附这位选手两榜中实际参加的成绩。</p>
    <div className="tools">{Object.entries(d.players).map(([id,x])=><button key={id} aria-pressed={uid===id}
      onClick={()=>choose(id)}>{x.name}{x[stage]?" ✓":""}</button>)}</div>
    <div className="tools">
      <button aria-pressed={stage==="before"} onClick={()=>select("before")}>赛前预测</button>
      <button aria-pressed={stage==="after"} onClick={()=>select("after")}>赛后感言</button>
      <button disabled={busy||!!message} onClick={()=>action(uid,stage)}>复制提问给 {p.name}</button>
    </div>
    {message&&<p>{message}</p>}
    <label>{p.name} 的原话<textarea value={message?p[stage]||"":text} disabled={!!message} maxLength={4000}
      placeholder="粘贴回答，最多 4000 字" onChange={e=>edit({...draft,[key]:e.target.value})}/></label>
    <div className="tools"><button className="primary" disabled={!!message||busy||!text.trim()||text.trim()===p[stage]}
      onClick={()=>action(uid,stage,text)}>保存回答</button></div>
  </section>
}

/** A portable, script-free spectator sheet. Keep submissions and private notes out. */
export function Programme({d}:{d:League}){
  const ref=useRef<HTMLElement>(null);
  const both=d.showcase!.duels!.all.both;
  const rotating=d.phases.showcase.seats<d.phases.showcase.ids.length;
  const best=Math.max(...Object.values(both));
  const gains=Object.entries(d.players).flatMap(([uid,x])=>{
    const a=x.versions[0]?.report?.parts?.common;
    const b=x.versions[3]?.report?.parts?.common;
    return a&&b?[{uid,gain:b.wins-a.wins}]:[];
  });
  const most=Math.max(0,...gains.map(r=>r.gain));
  const download=()=>{
    const html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'">'+
      '<title>豆场 · '+d.edition+' 赛后成绩单</title><style>'+
      'body{font:15px/1.65 system-ui;color:#262241;margin:32px auto;max-width:1080px;padding:0 16px}h2,h3{color:#6244c8}'+
      'table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{padding:9px;text-align:left;border-bottom:1px solid #e7e2f2}'+
      '.scroll-table{overflow-x:auto}small{display:block}.facts{display:flex;flex-wrap:wrap;gap:18px}em{color:#6843dc}p{overflow-wrap:anywhere}</style>'+
      '<body>'+ref.current!.outerHTML+'</body></html>';
    const url=URL.createObjectURL(new Blob([html],{type:"text/html;charset=utf-8"}));
    const link=document.createElement("a");
    link.href=url;
    link.download=d.edition+"-赛后成绩单.html";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  };
  return <details className="programme">
    <summary>赛后成绩单 · 身份记录与特别奖</summary>
    <p>先核对模型名称和参赛条件。下载内容含两榜、领先率、训练成绩和身份记录，不含源码、采访、战术说明与私人备注。</p>
    <button onClick={download}>下载离线成绩单</button>
    <article ref={ref}>
      <h2>豆场 · {d.edition}　糖豆人踩方块</h2>
      <p>裁判 v{d.version}。冠军由 {d.phases.final.ids.length} 人赛决定。挑战赛每场 {d.phases.showcase.seats} 人，仅供参考。{rotating&&"两位嘉宾每场参赛，免费选手轮换，参考榜按场均积分排名。"}</p>
      {(["final","showcase"] as const).map(k=>{
        const t=d[k]!.tables!;
        return <section key={k}>
          <h3>{d.phases[k].label} · {d[k]!.done} 场</h3>
          <div className="scroll-table"><table>
            <thead><tr><th>排名</th><th>选手</th><th>出场</th><th>{k==="showcase"&&rotating?"场均积分":"总积分"}</th><th>胜场</th><th>均排</th>
              {Object.entries(d.modes).map(([id,name])=><th key={id}>{name}名次</th>)}</tr></thead>
            <tbody>{t.all.map(r=><tr key={r.id}><td>{r.rank}</td><th>{d.players[r.id].name}</th>
              <td>{r.games}</td><td>{k==="showcase"&&rotating?r.perGame:r.points}</td><td>{r.wins}</td><td>{r.average}</td>
              {Object.keys(d.modes).map(m=><td key={m}>{t[m].find(x=>x.id===r.id)!.rank}</td>)}</tr>)}</tbody>
          </table></div>
        </section>
      })}
      <h3>特别奖 · 不计入积分</h3>
      {best>0&&<p>同时领先两位嘉宾最多　{Object.keys(both).filter(id=>both[id]===best).map(id=>d.players[id].name).join("、")}　{best} 场</p>}
      {gains.length===d.phases.showcase.ids.length&&most>0&&<p>固定对照进步最多　{gains.filter(r=>r.gain===most).map(r=>d.players[r.uid].name).join("、")}　V4 比 V1 多赢 {most} 场</p>}
      {!best&&(!most||gains.length!==d.phases.showcase.ids.length)&&<p>本届暂无符合条件的记录。</p>}
      <Comparisons d={d} duel={d.showcase!.duels!.all}/>
      <h3>参赛档案与训练记录</h3>
      <p>固定对照与隐藏陪练均列出胜场和实际场次。两类练习都不计入正式积分。身份与工具由主办方按实际界面记录。</p>
      {Object.values(d.players).filter(p=>p.sealedVersion && p.sealedVersion<4).map(p=>
        <p key={p.name}>{p.name} 因额度限制以 V{p.sealedVersion} 参赛，未进行后续轮次。全员 V4 进步奖不评选。</p>)}
      {Object.entries(d.revealed).map(([id,info])=><p key={id}>隐藏陪练 · {id==="mask_a"?"神秘甲":"神秘乙"}　{info}</p>)}
      <div className="scroll-table"><table>
        <thead><tr>{["选手","版本","实际模型","渠道","深度思考","额外工具","额度中断","固定对照胜场","隐藏陪练胜场"].map(l=><th key={l}>{l}</th>)}</tr></thead>
        <tbody>{Object.values(d.players).flatMap(p=>p.versions.map(r=>{
          const w=(s?:Stats)=>s?s.wins+"/"+s.games:"—";
          return <tr key={p.name+r.v}><th>{p.name}</th><td>V{r.v}</td><td>{r.model}</td><td>{r.channel}</td>
            <td>{r.conditions?.thinking||"未显示"}</td><td>{r.conditions?.tools||"未显示"}</td><td>{r.conditions?.interrupted||"未显示"}</td>
            <td>{w(r.report?.parts?.common)}</td><td>{w(r.report?.parts?.blind)}</td></tr>
        }))}</tbody>
      </table></div>
    </article>
  </details>
}
