import type {Artifact,JournalEvent,RunRecord} from "../../api/generated.ts";
import {isObject} from "../../api/validation.ts";

export const terminalStates=new Set(["completed","incomplete","failed","timed_out","cancelled","interrupted"]);
export function mapping(value:unknown):Record<string,unknown>{return isObject(value)?value:{};}
export function metadata(value:unknown):Record<string,unknown>{
  const data=mapping(value);
  return data.omitted==="metadata_only"?mapping(data.metadata):data;
}
export function observedNumber(value:unknown):number|null{
  return typeof value==="number"&&Number.isSafeInteger(value)&&value>=0?value:null;
}
export function observedText(value:unknown):string|null{return typeof value==="string"?value:null;}
export function formatValue(value:unknown):string{
  return value===undefined||value===null?"Unavailable":typeof value==="string"?value:JSON.stringify(value,null,2);
}
export type Span={id:string;parent:string|null;kind:"agent"|"tool";actor:string;label:string;seq:number;endSeq:number|null;status:string;durationMs:number|null;dispatched:boolean|null};
export function observedSpans(events:readonly JournalEvent[],terminal=false):Span[]{
  const spans=new Map<string,Span>();
  for(const event of events){
    const id=event.span_id;
    if(!id)continue;
    const meta=metadata(event.payload);
    if((event.kind==="agent_start"||event.kind==="tool_requested")&&!spans.has(id)){
      spans.set(id,{id,parent:event.parent_span_id,kind:event.kind==="agent_start"?"agent":"tool",actor:event.actor,label:observedText(meta.tool_name)??event.actor,seq:event.seq,endSeq:null,status:terminal?"End unavailable":"Open",durationMs:null,dispatched:null});
    }
    const span=spans.get(id);
    if(span&&span.endSeq===null&&((span.kind==="agent"&&event.kind==="agent_end")||(span.kind==="tool"&&["tool_end","tool_blocked"].includes(event.kind)))){
      span.status=event.status;span.endSeq=event.seq;span.durationMs=observedNumber(meta.duration_ms);span.dispatched=typeof meta.dispatched==="boolean"?meta.dispatched:null;
    }
  }
  return Array.from(spans.values());
}
// Exact matching observed timestamps, without estimating a missing end.
export function observedIntervals(events:readonly JournalEvent[],spans:readonly Span[]){
  const bySeq=new Map(events.map(e=>[e.seq,e]));
  return spans.flatMap(span=>{
    const start=bySeq.get(span.seq);
    if(!start||start.span_id!==span.id)return [];
    const startMs=observedNumber(start.elapsed_ms);
    if(startMs===null)return [];
    const end=span.endSeq===null?undefined:bySeq.get(span.endSeq);
    const value=end&&end.span_id===span.id&&end.run_id===start.run_id?observedNumber(end.elapsed_ms):null;
    const endMs=value!==null&&value>=startMs?value:null;
    return [{span,startMs,endMs}];
  });
}
const messageKinds=new Set(["request","clarification","agent_start","agent_end","model_request","model_response","model_error"]);
export function messageEvents(events:readonly JournalEvent[]):JournalEvent[]{return events.filter(e=>messageKinds.has(e.kind));}
const toolKinds=new Set(["tool_requested","tool_start","tool_result","tool_end","tool_blocked"]);
export function toolEvidence(events:readonly JournalEvent[]){
  const groups=new Map<string,JournalEvent[]>();
  for(const e of events)if(toolKinds.has(e.kind)){
    // An event without a span remains its own evidence record, never assigned to another tool.
    const key=e.span_id??"event:"+e.seq;
    const list=groups.get(key)??[];list.push(e);groups.set(key,list);
  }
  return Array.from(groups,([id,records])=>{
    const requested=records.find(e=>e.kind==="tool_requested"),admitted=records.find(e=>e.kind==="tool_start"),returned=records.filter(e=>e.kind==="tool_result"),end=records.find(e=>e.kind==="tool_end"||e.kind==="tool_blocked");
    const name=records.map(e=>observedText(metadata(e.payload).tool_name)).find(v=>v!==null)??"Tool name unavailable";
    const endMeta=metadata(end?.payload);
    return {id,name,records,requested,admitted,returned,end,dispatched:typeof endMeta.dispatched==="boolean"?endMeta.dispatched:null,durationMs:observedNumber(endMeta.duration_ms)};
  });
}
const usageKeys=["input_token_count","output_token_count","total_token_count"] as const;
export function observedMetrics(run:RunRecord,events:readonly JournalEvent[],partial:boolean){
  const raw=mapping(run.summary),summary=mapping(raw.metadata??raw),recorded=mapping(summary.metrics);
  if(Object.keys(recorded).length)return {source:"Recorded summary",metrics:recorded};
  const counts=(kind:string)=>events.filter(e=>e.kind===kind).length;
  const requests=counts("model_request"),responses=events.filter(e=>e.kind==="model_response");
  const totals:Record<string,number|null>={},subtotal:Record<string,number|null>={},coverage:Record<string,{observed_turns:number;total_turns:number}>={};
  for(const k of usageKeys){
    const known=responses.map(e=>observedNumber(mapping(metadata(e.payload).usage)[k])).filter((n):n is number=>n!==null);
    const sum=known.reduce((n,v)=>n+v,0);const safe=known.length&&Number.isSafeInteger(sum)?sum:null;
    subtotal[k]=safe;totals[k]=!partial&&known.length===requests?safe:null;coverage[k]={observed_turns:known.length,total_turns:requests};
  }
  const lastCharge=events.slice().reverse().filter(e=>e.kind==="tool_start").map(e=>observedNumber(mapping(metadata(e.payload).counters).charged_tool_calls)).find(n=>n!==null)??null;
  return {source:partial?"Observed events (partial)":"Observed events",metrics:{
    agent_invocations:counts("agent_start"),agent_ends:counts("agent_end"),model_turns:requests,model_responses:responses.length,
    model_errors:counts("model_error"),tool_requests:counts("tool_requested"),tool_admitted:counts("tool_start"),
    tool_ok:events.filter(e=>e.kind==="tool_end"&&e.status==="ok").length,tool_error:events.filter(e=>e.kind==="tool_end"&&e.status==="error").length,
    tool_blocked:counts("tool_blocked"),transport_attempts:counts("provider_attempt")||null,transport_retries:counts("provider_attempt")?counts("provider_retry"):null,
    validation_callbacks:counts("validation"),token_usage:totals,usage_coverage:coverage,usage_observed_subtotal:subtotal,runtime_counters:{charged_tool_calls:lastCharge,charged_model_turns:null}
  }};
}
export function comparableArtifacts(artifacts:readonly Artifact[]):Artifact[]{
  return artifacts.filter(a=>["requirements","architecture","candidate","review","plan_result"].includes(a.kind)&&a.omissions===0&&a.payload!==null&&a.payload!==undefined&&!mapping(a.payload).omitted);
}
function sorted(value:unknown):unknown{
  if(Array.isArray(value))return value.map(sorted);
  if(isObject(value))return Object.fromEntries(Object.keys(value).sort().map(k=>[k,sorted(value[k])]));
  return value;
}
// A bounded, field-based diff of the two actual captured payloads, not an inferred plan revision.
export function compareArtifacts(before:Artifact,after:Artifact){
  if(before.run_id!==after.run_id||before.kind!==after.kind||before.seq>=after.seq||comparableArtifacts([before,after]).length!==2)throw Error("Comparable visible artifacts required");
  const left=mapping(before.payload),right=mapping(after.payload);
  const objectPair=isObject(before.payload)&&isObject(after.payload);
  const keys=objectPair?[...new Set([...Object.keys(left),...Object.keys(right)])].sort():["payload"];
  const changes=keys.flatMap(key=>{
    const a=objectPair?left[key]:before.payload,b=objectPair?right[key]:after.payload;
    return JSON.stringify(sorted(a))===JSON.stringify(sorted(b))?[]:[{key,before:a,after:b}];
  });
  return {changes:changes.slice(0,200),truncated:changes.length>200};
}
export function resultArtifact(run:RunRecord,artifacts:readonly Artifact[]):Artifact|null{
  const raw=mapping(run.summary),id=mapping(raw.metadata??raw).result_artifact_id;
  return artifacts.find(a=>a.run_id===run.run_id&&a.kind==="plan_result"&&a.artifact_id===id)??null;
}
export function reviewTarget(review:Artifact,artifacts:readonly Artifact[]):Artifact|null{
  if(review.kind!=="review"||review.omissions!==0)return null;
  const ref=mapping(review.payload).reviewed_candidate_ref;
  return typeof ref==="string"?artifacts.find(a=>a.run_id===review.run_id&&a.kind==="candidate"&&a.artifact_id===ref&&a.seq<review.seq)??null:null;
}

export type MessageObservation={id:string;event:JournalEvent;label:string;role:string|null;content:unknown};
export function messageObservations(events:readonly JournalEvent[]):MessageObservation[]{
  return messageEvents(events).flatMap<MessageObservation>(event=>{
    const envelope=mapping(event.payload),response=mapping(envelope.response);
    const groups=[["Messages",envelope.messages],["Response messages",response.messages],["SDK instruction field",envelope.system_instructions]] as const;
    const records=groups.flatMap<MessageObservation>(([label,raw])=>Array.isArray(raw)?raw.map((value,index)=>({id:event.seq+":"+label+":"+index,event,label,role:observedText(mapping(value).role),content:mapping(value).contents??value})):[]);
    return records.length?records:[{id:event.seq+":envelope",event,label:"Recorded envelope",role:null,content:event.payload}];
  });
}
export function knowledgeEvidence(events:readonly JournalEvent[]){
  return toolEvidence(events).filter(g=>g.name==="search_knowledge").flatMap(g=>g.returned.flatMap(e=>{
    const raw=mapping(e.payload).result;
    let decoded:unknown=raw;
    if(typeof raw==="string"&&raw.length<=262144){try{decoded=JSON.parse(raw);}catch{return [];}}
    const result=mapping(decoded);
    if(result.ok!==true||!Array.isArray(result.chunks))return [];
    return result.chunks.flatMap((chunk,index)=>{
      const row=mapping(chunk);
      if(typeof row.id!=="string"||typeof row.source!=="string"||typeof row.text!=="string"||typeof row.score!=="number"||!Number.isFinite(row.score))return [];
      return [{key:e.seq+":"+index,seq:e.seq,spanId:g.id,id:row.id,source:row.source,text:row.text,score:row.score,query:observedText(mapping(mapping(g.requested?.payload).arguments).query)}];
    });
  }));
}
export function mcpDiscovery(events:readonly JournalEvent[]){
  return events.filter(e=>e.kind==="feedback"&&metadata(e.payload).stage==="mcp_discovery"&&metadata(e.payload).protocol==="mcp_stdio");
}

// Readable projections only; never decode an arbitrary JSON string or infer a role.
export function durationLabel(value:unknown):string{
  return typeof value==="number"&&Number.isFinite(value)&&value>=0?(value>=1000?(value/1000).toFixed(2)+" s":value+" ms"):"Unavailable";
}
export function messageExcerpt(value:unknown):string{
  if(typeof value==="string")return value;
  if(Array.isArray(value))return value.map(messageExcerpt).filter(Boolean).join("\n");
  if(isObject(value)){if(typeof value.text==="string")return value.text; if(typeof value.content==="string")return value.content; if(Array.isArray(value.contents))return messageExcerpt(value.contents);}
  return "";
}

export function plainMessageText(value:unknown):string|null{
  if(typeof value==="string")return value;
  if(Array.isArray(value)){
    if(!value.length)return null;
    const items=value.map(plainMessageText);return items.every((x):x is string=>x!==null)?items.join("\n"):null;
  }
  if(isObject(value)&&value.type==="text"&&typeof value.text==="string")return value.text;
  return null;
}
export function budgetProgress(used:unknown,limit:unknown){
  const u=observedNumber(used),l=observedNumber(limit);
  return u===null||l===null||l===0?null:{used:u,limit:l,percent:Math.min(100,u/l*100)};
}
