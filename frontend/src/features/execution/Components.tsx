import {useState} from "react";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import type {JournalEvent} from "../../api/generated";
import type {Span} from "./evidence";
import {formatValue,observedIntervals} from "./evidence";

export function Metric({label,value,note}:{label:string;value:unknown;note?:string}){
  return <Card className="p-4"><p className="text-xs text-slate">{label}</p><p className="mt-2 break-all text-xl font-semibold">{formatValue(value)}</p>{note&&<p className="mt-1 text-xs text-slate">{note}</p>}</Card>;
}
export function Payload({title,value}:{title:string;value:unknown}){
  return <section className="min-w-0"><h3 className="mb-2 text-xs font-semibold">{title}</h3><pre tabIndex={0} className="max-h-80 overflow-auto whitespace-pre-wrap break-all rounded-lg border border-line bg-canvas p-3 text-xs">{formatValue(value)}</pre></section>;
}
export function EventInspector({event}:{event:JournalEvent|undefined}){
  return <Card className="min-w-0 p-4"><h2 className="font-semibold">Selected event</h2>{!event?<p className="mt-2 text-sm text-slate">No observed event selected.</p>:<div className="mt-3 space-y-3 text-xs break-all"><p className="font-semibold">#{event.seq} · {event.kind} · {event.status}</p><p>Actor: {event.actor}</p><p>Observed elapsed: {event.elapsed_ms} ms</p><p>Timestamp: {event.timestamp_utc}</p><p>Span: {event.span_id??"Unavailable"}</p><p>Parent span: {event.parent_span_id??"Unavailable"}</p><p>Redactions: {event.redactions} · Omissions: {event.omissions}</p><Payload title="Captured payload (inert)" value={event.payload}/></div>}</Card>;
}
export function Timeline({events,selected,onSelect}:{events:readonly JournalEvent[];selected?:number;onSelect:(seq:number)=>void}){
  return events.length?<ol className="space-y-2">{events.map(event=><li key={event.seq}><button type="button" aria-pressed={selected===event.seq} className={"w-full rounded-lg border p-3 text-left text-xs focus-visible:ring-2 focus-visible:ring-focus "+(selected===event.seq?"border-brand bg-brand-soft":"border-line bg-white")} onClick={()=>onSelect(event.seq)}><div className="flex flex-wrap justify-between gap-2"><strong>#{event.seq} · {event.actor}</strong><span>{event.elapsed_ms} ms</span></div><p className="mt-1 break-all">{event.kind} · {event.status}</p><p className="mt-1 text-slate">Redactions {event.redactions} · Omissions {event.omissions}</p></button></li>)}</ol>:<StatePanel type="empty" title="No observed events" message="No matching retained events have been loaded."/>;
}
export function SpanGraph({spans,onSelect}:{spans:Span[];onSelect:(seq:number)=>void}){
  const [page,setPage]=useState(0);
  const size=20,index=Math.min(page,Math.max(0,Math.ceil(spans.length/size)-1)),visible=spans.slice(index*size,(index+1)*size);
  const byId=new Map(spans.map(s=>[s.id,s]));
  const depth=(s:Span)=>{
    const seen=new Set([s.id]);let parent=s.parent,d=0;
    while(parent&&byId.has(parent)&&!seen.has(parent)&&d<4){seen.add(parent);d++;parent=byId.get(parent)!.parent;}
    return d;
  };
  const nodes=visible.map((s,i)=>({...s,x:20+depth(s)*120,y:20+i*66}));
  const positions=new Map(nodes.map(s=>[s.id,s]));
  return <Card className="min-w-0 p-4"><h2 className="font-semibold">Agent collaboration map</h2><p className="mt-1 text-xs text-slate">Only observed start/end spans and exact parent IDs. Chronology is independent of edges.</p>
    {!spans.length?<div className="mt-3"><StatePanel type="empty" title="No recorded agent/tool spans" message="Missing spans are not reconstructed."/></div>:<>
    <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-canvas" tabIndex={0} aria-label="Observed collaboration diagram">
      <svg role="img" aria-label="Observed agent and tool span graph, detailed accessible links below" width="730" height={Math.max(100,nodes.length*66+20)} viewBox={"0 0 730 "+Math.max(100,nodes.length*66+20)}>
        {nodes.map(s=>{const p=s.parent?positions.get(s.parent):null;return p?<path key={"edge-"+s.id} d={"M "+(p.x+95)+" "+(p.y+48)+" L "+(s.x+10)+" "+s.y} fill="none" stroke="#7186ac" strokeWidth="1.5"/>:null;})}
        {nodes.map(s=><g key={s.id}><rect x={s.x} y={s.y} width="205" height="48" rx="8" fill={s.kind==="agent"?"#ebf0ff":"#e3f6f2"} stroke="#a9b5cb"/><text x={s.x+9} y={s.y+17} fontSize="11" fill="#152239">#{s.seq} {s.label.slice(0,26)}</text><text x={s.x+9} y={s.y+34} fontSize="10" fill="#58677c">{s.status.slice(0,25)}</text></g>)}
      </svg>
    </div>
    <div className="my-3 flex flex-wrap items-center gap-2 text-xs"><Button variant="secondary" disabled={index===0} onClick={()=>setPage(index-1)}>Previous spans</Button><span>{index*size+1}–{index*size+visible.length} of {spans.length} observed</span><Button variant="secondary" disabled={(index+1)*size>=spans.length} onClick={()=>setPage(index+1)}>Next spans</Button></div>
    <ul className="max-h-56 space-y-2 overflow-auto text-xs">{visible.map(s=><li key={s.id} className="break-all rounded border border-line p-2"><button className="font-semibold text-brand underline" onClick={()=>onSelect(s.seq)}>#{s.seq} {s.label}</button> · {s.status} · parent {s.parent?(byId.has(s.parent)?s.parent+" (observed)":s.parent+" (start unavailable)"):"Not recorded"} · end {s.endSeq??"Unavailable"}</li>)}</ul>
    </>}</Card>;
}

export function AgentActivity({events,spans,selected,onSelect}:{events:readonly JournalEvent[];spans:Span[];selected?:number;onSelect:(seq:number)=>void}){
  const intervals=observedIntervals(events,spans),[page,setPage]=useState(0),size=10;
  const index=Math.min(page,Math.max(0,Math.ceil(intervals.length/size)-1));
  const visible=intervals.slice(index*size,(index+1)*size);
  const horizon=intervals.reduce((max,row)=>Math.max(max,row.startMs,row.endMs??0),1);
  return <Card className="min-w-0 p-4"><h2 className="font-semibold">Agent activity</h2><p className="mt-1 text-xs text-slate">Exact observed elapsed-time intervals. Nested spans may overlap. Missing ends are points, not estimated durations.</p>
    {!visible.length?<p className="mt-3 text-sm text-slate">No usable elapsed-time observations.</p>:<><div className="mt-3 overflow-x-auto" tabIndex={0} aria-label="Observed elapsed-time intervals"><div className="min-w-[420px]"><div className="grid grid-cols-[150px_1fr] gap-3 border-b border-line px-2 py-2 text-[10px] text-slate"><span>Observed span</span><div className="flex justify-between">{[0,.25,.5,.75,1].map(f=><span key={f}>{Number((horizon*f).toPrecision(4))} ms</span>)}</div></div>{visible.map(({span,startMs,endMs})=><button type="button" key={span.id} aria-pressed={selected===(endMs===null?span.seq:span.endSeq)} onClick={()=>onSelect(endMs===null?span.seq:span.endSeq!)} className="grid w-full grid-cols-[150px_1fr] items-center gap-3 border-b border-line px-2 py-2 text-left text-xs hover:bg-canvas focus-visible:ring-2 focus-visible:ring-focus"><span className="break-all font-semibold">#{span.seq} {span.label}</span><div><div className="relative h-4 rounded bg-canvas"><span aria-hidden="true" className={"absolute top-0 h-4 rounded "+(span.kind==="tool"?"bg-[#947bd0]":span.actor==="ProjectPlanner"?"bg-teal":span.actor==="PlanCritic"?"bg-critical":"bg-brand")} style={{left:Math.min(99,startMs/horizon*100)+"%",width:endMs===null||endMs===startMs?"4px":(endMs-startMs)/horizon*100+"%"}}/></div><p className="mt-1 text-[10px] text-slate">{startMs} ms → {endMs===null?"End unavailable":endMs+" ms"} · {span.status}</p></div></button>)}</div></div><div className="mt-3 flex flex-wrap items-center gap-2 text-xs"><Button variant="secondary" disabled={index===0} onClick={()=>setPage(index-1)}>Previous intervals</Button><span>{index*size+1}–{index*size+visible.length} of {intervals.length}</span><Button variant="secondary" disabled={(index+1)*size>=intervals.length} onClick={()=>setPage(index+1)}>Next intervals</Button></div></>}
  </Card>;
}
