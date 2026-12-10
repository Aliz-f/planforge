import type {JournalEvent} from "../../api/generated.ts";
import {mapping,messageEvents,messageObservations,observedText,metadata} from "./evidence.ts";
export type Boundary={id:string;kind:"agent"|"model"|"tool"|"request"|"clarification";records:JournalEvent[];start?:JournalEvent;end?:JournalEvent};
const kinds={
  agent:{start:"agent_start",ends:["agent_end"]},
  model:{start:"model_request",ends:["model_response","model_error"]},
  tool:{start:"tool_requested",ends:["tool_end","tool_blocked"]}
} as const;
// Match only exact run, span, parent, actor and ordered unique boundaries.
// A missing, conflicting or duplicated boundary remains an independent observation.
export function messageBoundaries(events:readonly JournalEvent[],kind:"agent"|"model"|"tool"):Boundary[]{
  const spec=kinds[kind],groups=new Map<string,JournalEvent[]>();
  const relevant=events.filter(e=>e.kind===spec.start||(spec.ends as readonly string[]).includes(e.kind)||(kind==="tool"&&["tool_start","tool_result"].includes(e.kind)));
  for(const e of relevant){
    const key=e.span_id?JSON.stringify([e.run_id,e.span_id,e.parent_span_id,e.actor]):"event:"+e.run_id+":"+e.seq;
    const records=groups.get(key)??[];records.push(e);groups.set(key,records);
  }
  const result:Boundary[]=[];
  for(const records of groups.values()){
    records.sort((a,b)=>a.seq-b.seq);
    const starts=records.filter(e=>e.kind===spec.start),ends=records.filter(e=>(spec.ends as readonly string[]).includes(e.kind));
    if(starts.length===1&&ends.length<=1&&(!ends.length||starts[0].seq<ends[0].seq)&&records.every(e=>e.seq>=starts[0].seq&&(!ends.length||e.seq<=ends[0].seq))){
      result.push({id:kind+":"+starts[0].run_id+":"+starts[0].seq,kind,records,start:starts[0],end:ends[0]});
    }else for(const e of records)result.push({id:kind+":"+e.run_id+":"+e.seq,kind,records:[e],start:e.kind===spec.start?e:undefined,end:(spec.ends as readonly string[]).includes(e.kind)?e:undefined});
  }
  return result.sort((a,b)=>a.records[0].seq-b.records[0].seq);
}
export function activityBoundaries(events:readonly JournalEvent[]):Boundary[]{
  const single=events.filter(e=>e.kind==="request"||e.kind==="clarification").map(e=>({id:e.kind+":"+e.run_id+":"+e.seq,kind:e.kind as "request"|"clarification",records:[e],start:e}));
  return [...single,...messageBoundaries(events,"agent"),...messageBoundaries(events,"tool")].sort((a,b)=>a.records[0].seq-b.records[0].seq);
}
export function messageEvidenceEvents(events:readonly JournalEvent[]){
  return [...messageEvents(events),...events.filter(e=>["tool_requested","tool_start","tool_result","tool_end","tool_blocked"].includes(e.kind))].sort((a,b)=>a.seq-b.seq);
}
export function roleLabel(role:string|null){
  return role==="user"?"Model input (user role)":role==="assistant"?"Model output (assistant role)":role==="tool"?"Tool result (tool role)":role==="system"?"System instruction":role==="developer"?"Developer instruction":role?"Recorded role: "+role:"Role not recorded";
}
export function boundaryLabel(b:Boundary){
  if(b.kind==="request")return "Application request";
  if(b.kind==="clarification")return "Clarification record";
  if(b.kind==="agent")return b.start?"Agent invocation":"Agent outcome (start unavailable)";
  if(b.kind==="model")return b.start?"Model turn":"Model outcome (request unavailable)";
  return b.records.map(e=>observedText(metadata(e.payload).tool_name)).find(x=>x!==null)??"Tool name unavailable";
}
function omitted(v:unknown):boolean{
  if(Array.isArray(v))return v.some(omitted);
  if(v&&typeof v==="object"){const r=mapping(v);return "omitted" in r||"__omitted__" in r||Object.values(r).some(omitted);}
  return false;
}
function canonical(v:unknown):unknown{
  if(Array.isArray(v))return v.map(canonical);
  if(v&&typeof v==="object"){const r=mapping(v);return Object.fromEntries(Object.keys(r).sort().map(k=>[k,canonical(r[k])]));}
  return v;
}
// A repeated prefix is only identified between consecutive requests belonging
// to the same exact agent span. Never deduplicate output, other agents, omitted
// content or unrelated identical messages. Nothing is removed from the journal.
export function modelContext(turns:readonly Boundary[],turn:Boundary){
  const request=turn.start;
  const rows=request?messageObservations([request]):[];
  const normal=rows.filter(m=>m.label==="Messages"),instructions=rows.filter(m=>m.label==="SDK instruction field");
  const prior=request?.parent_span_id?turns.filter(t=>t!==turn&&t.start&&t.start.seq<request.seq&&t.start.run_id===request.run_id&&t.start.actor===request.actor&&t.start.parent_span_id===request.parent_span_id).at(-1):undefined;
  const previous=prior?.start;
  let repeated=0;
  if(request&&previous&&prior?.end&&prior.end.seq<request.seq&&request.redactions===0&&previous.redactions===0&&request.omissions===0&&previous.omissions===0){
    const a=mapping(previous.payload).messages,b=mapping(request.payload).messages;
    if(Array.isArray(a)&&Array.isArray(b)&&!omitted(a)&&!omitted(b)){
      while(repeated<Math.min(a.length,b.length)&&JSON.stringify(canonical(a[repeated]))===JSON.stringify(canonical(b[repeated])))repeated++;
    }
  }
  return {repeated:normal.slice(0,repeated),newInputs:normal.slice(repeated),instructions,other:rows.filter(m=>m.label!=="Messages"&&m.label!=="SDK instruction field"),previousSeq:repeated?previous?.seq:undefined};
}
export function contentDescription(value:unknown):string{
  const parts=Array.isArray(value)?value:[value];
  const labels=parts.map(part=>{const p=mapping(part);if(p.type==="function_call")return "Tool call: "+(observedText(p.name)??"Name unavailable");if(p.type==="function_result")return "Tool result";if(p.type==="text"&&typeof p.text==="string")return p.text.slice(0,200);if(typeof part==="string")return part.slice(0,200);if(p.omitted)return "Content omitted";if(p.type==="error")return "Recorded error";return "Structured recorded fields";});
  return labels.join(" · ").slice(0,240)||"No content recorded";
}
