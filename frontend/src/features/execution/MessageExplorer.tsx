import {useMemo,useState} from "react";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {ReadableDetails,ReadableValue} from "../../components/ui/ReadableDetails";
import {LocalDateTime,ReadableIdentity} from "../../components/ui/ReadableIdentity";
import {displayStatus} from "../../components/ui/format";
import {inputStyle} from "../workspace/Shared";
import {durationLabel,formatValue,mapping,messageObservations,metadata,plainMessageText,type MessageObservation} from "./evidence";
import {activityBoundaries,boundaryLabel,contentDescription,messageBoundaries,messageEvidenceEvents,modelContext,roleLabel,type Boundary} from "./messageModel";
import type {JournalEvent} from "../../api/generated";
import type {ViewProps} from "./Views";

function CapturedContent({value}:{value:unknown}){
  const plain=plainMessageText(value);
  if(plain!==null)return <p className="whitespace-pre-wrap break-words leading-relaxed">{plain}</p>;
  const parts=Array.isArray(value)?value:[value];
  return <div className="space-y-3">{parts.map((part,i)=>{
    const p=mapping(part);
    if(p.type==="function_call")return <div key={i} className="rounded-lg border border-line p-3"><h4 className="font-semibold text-teal">Tool call: {typeof p.name==="string"?p.name:"Name unavailable"}</h4><p className="my-1 text-xs text-slate">Call ID: <ReadableIdentity value={typeof p.call_id==="string"?p.call_id:null} label="call ID"/></p><ReadableDetails title="Recorded arguments" value={p.arguments}/></div>;
    if(p.type==="function_result")return <div key={i} className="rounded-lg border border-line p-3"><h4 className="font-semibold">Tool result</h4><p className="my-1 text-xs text-slate">Call ID: <ReadableIdentity value={typeof p.call_id==="string"?p.call_id:null} label="call ID"/></p><ReadableDetails title="Recorded result" value={p.result}/></div>;
    if(p.type==="text"&&typeof p.text==="string")return <p key={i} className="whitespace-pre-wrap break-words leading-relaxed">{p.text}</p>;
    return <ReadableDetails key={i} title="Recorded fields" value={part}/>;
  })}</div>;
}
function Observations({rows}:{rows:MessageObservation[]}){
  return rows.length?<div className="space-y-3">{rows.map(m=><section key={m.id} className="min-w-0 rounded-lg border border-line p-3"><p className="mb-2 text-xs font-semibold text-slate">#{m.event.seq} · {roleLabel(m.role)}</p><div className="max-h-80 overflow-auto break-words text-sm"><CapturedContent value={m.content}/></div></section>)}</div>:<p className="text-sm text-slate">No message content recorded.</p>;
}
function Collapsed({title,rows,note}:{title:string;rows:MessageObservation[];note?:string}){
  return rows.length?<details className="rounded-lg border border-line p-3"><summary className="cursor-pointer break-words text-sm font-semibold">{title} ({rows.length})</summary>{note&&<p className="mt-2 text-xs text-slate">{note}</p>}<div className="mt-3"><Observations rows={rows}/></div></details>:null;
}
function EventFacts({event}:{event:JournalEvent}){
  return <div className="space-y-1 text-xs text-slate"><p>Event #{event.seq} · {displayStatus(event.kind)} · {displayStatus(event.status)}</p><p>{event.actor} · {durationLabel(event.elapsed_ms)} · <LocalDateTime value={event.timestamp_utc}/></p><p>Redactions: {event.redactions} · Omissions: {event.omissions}</p><p>Span: <ReadableIdentity key={event.span_id??"none"} value={event.span_id} label="span ID"/> · Parent: <ReadableIdentity key={event.parent_span_id??"none"} value={event.parent_span_id} label="parent span ID"/></p></div>;
}
function BoundaryDetail({item,turns}:{item:Boundary;turns:Boundary[]}){
  const first=item.records[0],last=item.end,model=item.kind==="model";
  const input=model?modelContext(turns,item):null;
  const outputs=last?messageObservations([last]):[];
  const startRows=item.start?messageObservations([item.start]):[];
  return <div className="space-y-3"><h3 className="text-base font-semibold">{first.actor} · {boundaryLabel(item)}</h3><EventFacts event={first}/>{last&&last!==first&&<p className="text-xs font-semibold text-slate">End #{last.seq} · {displayStatus(last.status)} · {durationLabel(metadata(last.payload).duration_ms)}</p>}{!last&&["agent","model","tool"].includes(item.kind)&&<p className="text-xs text-slate">End not present in loaded evidence.</p>}
    {item.kind==="request"||item.kind==="clarification"?<ReadableDetails title="Recorded application input" value={first.payload}/>:model?<><h4 className="text-sm font-semibold">Model response</h4>{last?<Observations rows={outputs}/>:<p className="text-sm text-slate">Response not observed.</p>}<Collapsed title="Request context" rows={input!.newInputs} note="Inputs supplied to the model, not necessarily human-authored."/><Collapsed title="Repeated request prefix" rows={input!.repeated} note={"Exactly matches captured prefix of request #"+input!.previousSeq+" in this agent invocation. Retained in full."}/><Collapsed title="SDK instruction fields" rows={input!.instructions}/><Collapsed title="Other request evidence" rows={input!.other}/></>:item.kind==="agent"?<><h4 className="text-sm font-semibold">Recorded agent outcome</h4>{last?<Observations rows={outputs}/>:<p className="text-sm text-slate">Outcome not observed.</p>}<Collapsed title="Agent input context" rows={startRows} note="Agent invocation input, not a separate model request or human message."/></>:<><h4 className="text-sm font-semibold">Recorded tool operations</h4>{item.records.map(e=><ReadableDetails key={e.seq} title={"#"+e.seq+" · "+displayStatus(e.kind)} value={e.payload}/>)}</>}
    <details className="rounded-lg border border-line p-3"><summary className="cursor-pointer text-sm font-semibold">Exact captured evidence ({item.records.length} events)</summary>{item.records.map(e=><div key={e.seq} className="mt-3"><EventFacts event={e}/><pre tabIndex={0} className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap break-words rounded bg-canvas p-2 text-xs">{formatValue(e.payload)}</pre></div>)}</details></div>;
}
type Mode="activity"|"model"|"raw";
export function Messages({evidence}:ViewProps){
  const [mode,setMode]=useState<Mode>("activity"),[query,setQuery]=useState(""),[selected,setSelected]=useState(""),[limit,setLimit]=useState(20);
  const activity=useMemo(()=>activityBoundaries(evidence.events),[evidence.events]);
  const turns=useMemo(()=>messageBoundaries(evidence.events,"model"),[evidence.events]);
  const raw=useMemo(()=>messageEvidenceEvents(evidence.events),[evidence.events]);
  const matches=(e:JournalEvent,label:string)=>!query||[e.actor,e.seq,e.kind,e.status,label].join(" ").toLowerCase().includes(query.toLowerCase());
  const groups=(mode==="activity"?activity:turns).filter(b=>b.records.some(e=>matches(e,boundaryLabel(b))));
  const records=raw.filter(e=>matches(e,""));
  const chosen=groups.find(b=>b.id===selected)??groups[0],event=records.find(e=>"raw:"+e.seq===selected)??records[0];
  const count=mode==="raw"?records.length:groups.length;
  function switchMode(next:Mode){setMode(next);setSelected("");setQuery("");setLimit(20);}
  return <div className="space-y-3"><Card className="p-4"><h2 className="font-semibold">Message explorer</h2><p className="mt-2 text-xs text-slate">Observable message records grouped by exact recorded boundaries. Inputs and outputs are not inferred dialogue. The journal and exports retain every observation.</p><div role="group" aria-label="Message explorer view" className="mt-3 flex flex-wrap gap-2">{([["activity","Agent activity"],["model","Model turns"],["raw","Raw evidence"]] as const).map(([id,label])=><Button key={id} variant={mode===id?"teal":"secondary"} aria-pressed={mode===id} onClick={()=>switchMode(id)}>{label}</Button>)}</div><p className="mt-3 text-xs text-slate">{mode==="activity"?"Agent and tool boundaries in recorded sequence; select an invocation to inspect its outcome and input context.":mode==="model"?"One observed model boundary per turn. Request context and repeated prefixes are collapsed by default.": "Every loaded message and tool event, including repeated context, instructions and missing content. Other journal events are available in Event stream."}</p><label className="mt-3 block text-xs">Search sequence, actor or event<input className={inputStyle} value={query} onChange={e=>{setQuery(e.target.value);setSelected("");setLimit(20);}}/></label><p className="mt-2 text-xs text-slate">Showing {Math.min(limit,count)} of {count} matching loaded {mode==="raw"?"events":"boundaries"}{evidence.page?.more?" · More journal pages available":""}</p></Card>
    <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]"><Card className="min-w-0 p-3"><ol className="divide-y divide-line">{mode==="raw"?records.slice(0,limit).map(e=><li key={e.seq}><button data-message-event={e.seq} type="button" aria-pressed={event?.seq===e.seq} className={"w-full rounded p-3 text-left text-xs "+(event?.seq===e.seq?"bg-brand-soft":"hover:bg-canvas")} onClick={()=>setSelected("raw:"+e.seq)}><strong>#{e.seq} · {displayStatus(e.kind)}</strong><p className="mt-1 break-words text-slate">{e.actor} · {durationLabel(e.elapsed_ms)} · {displayStatus(e.status)}</p></button></li>):groups.slice(0,limit).map(b=>{const first=b.records[0],last=b.end;const preview=last&&b.kind!=="tool"?messageObservations([last]).map(m=>contentDescription(m.content)).join(" · "):"";return <li key={b.id}><button data-message-boundary={b.kind} type="button" aria-pressed={chosen?.id===b.id} className={"w-full rounded p-3 text-left text-xs "+(chosen?.id===b.id?"bg-brand-soft":"hover:bg-canvas")} onClick={()=>setSelected(b.id)}><p className="font-semibold">{first.actor} · {boundaryLabel(b)}</p><p className="mt-1 text-slate">#{first.seq}{last&&last!==first?" → #"+last.seq:""} · {durationLabel(first.elapsed_ms)} · {last?displayStatus(last.status):b.kind==="request"||b.kind==="clarification"?displayStatus(first.status):"End not observed"}</p>{preview&&<p className="mt-1 line-clamp-2 break-words text-slate">{preview}</p>}</button></li>;})}</ol>{!count&&<p className="p-3 text-sm text-slate">No matching recorded observations.</p>}{count>limit&&<Button variant="secondary" onClick={()=>setLimit(n=>n+20)}>Show more observations</Button>}</Card>
    <Card className="h-fit min-w-0 p-4 xl:sticky xl:top-4"><h2 className="mb-3 font-semibold">{mode==="raw"?"Selected raw event":"Selected observation"}</h2>{mode==="raw"?event?<><EventFacts event={event}/><pre tabIndex={0} className="mt-3 max-h-[32rem] overflow-auto whitespace-pre-wrap break-words rounded bg-canvas p-3 text-xs">{formatValue(event.payload)}</pre></>:<p className="text-sm text-slate">No selected event.</p>:chosen?<BoundaryDetail key={chosen.id} item={chosen} turns={turns}/>:<p className="text-sm text-slate">No selected observation.</p>}</Card></div></div>;
}
