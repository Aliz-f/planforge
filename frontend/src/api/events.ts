import type { Artifact, EventPage, JournalEvent } from "./generated.ts";
import { ApiFailure, PlanForgeApi, safeApiError } from "./client.ts";
import { eventPage } from "./validation.ts";
const TERMINAL=new Set(["completed","incomplete","failed","timed_out","cancelled","interrupted"]);
const invalid=()=>new ApiFailure(0,"invalid_event_page","Invalid execution evidence. Refresh the exact run.");
const same=(a:unknown,b:unknown):boolean=>JSON.stringify(a)===JSON.stringify(b);
export function settled(page:EventPage):boolean {
  return !page.more&&TERMINAL.has(page.status.state)&&!page.status.live_pending&&!page.status.operation_settlement_unknown;
}
export class EventAccumulator {
  readonly runId:string;
  #cursor=0;
  #events:JournalEvent[]=[];
  #artifacts=new Map<string,Artifact>();
  #page:EventPage|null=null;
  constructor(runId:string) { if(!/^[A-Za-z0-9_-]{1,64}$/.test(runId)) throw invalid(); this.runId=runId; }
  get cursor(){ return this.#cursor; }
  get events():readonly JournalEvent[]{ return this.#events.slice(); }
  get artifacts():readonly Artifact[]{ return Array.from(this.#artifacts.values()); }
  get page(){ return this.#page; }
  append(value:unknown):EventPage {
    if(!eventPage(value)||value.run.run_id!==this.runId||value.cursor<this.#cursor||value.cursor>2000||value.events.length>100||value.artifacts.length>value.events.length||
       (value.more&&!value.events.length)) throw invalid();
    const page=value, fresh:JournalEvent[]=[];
    const pageSeqs=new Set<number>(); let prev=0;
    for(const event of page.events) {
      if(event.run_id!==this.runId||event.seq<1||event.seq<=prev) throw invalid();
      if(prev&&event.seq!==prev+1) throw invalid(); prev=event.seq; pageSeqs.add(event.seq);
      if(event.seq<=this.#cursor) { if(!same(this.#events[event.seq-1],event)) throw invalid(); }
      else { if(event.seq!==this.#cursor+fresh.length+1) throw invalid(); fresh.push(event); }
    }
    if(page.cursor!==this.#cursor+fresh.length||(page.events.length&&prev!==page.cursor)) throw invalid();
    const newArtifacts:Artifact[]=[]; const artifactIds=new Set<string>(),artifactSeqs=new Set<number>();
    for(const a of page.artifacts) {
      if(a.run_id!==this.runId||!pageSeqs.has(a.seq)||artifactIds.has(a.artifact_id)||artifactSeqs.has(a.seq)) throw invalid();
      artifactIds.add(a.artifact_id); artifactSeqs.add(a.seq);
      const old=this.#artifacts.get(a.artifact_id);
      if(a.seq<=this.#cursor) { if(!old||!same(old,a)) throw invalid(); }
      else { if(old) throw invalid(); newArtifacts.push(a); }
    }
    for(const event of page.events) if(event.seq<=this.#cursor) {
      const prior=Array.from(this.#artifacts.values()).find(a=>a.seq===event.seq);
      if(prior&&!artifactIds.has(prior.artifact_id)) throw invalid();
    }
    // Commit only after every identity, sequence and artifact check succeeds.
    this.#events.push(...fresh); for(const a of newArtifacts)this.#artifacts.set(a.artifact_id,a);
    this.#cursor=page.cursor; this.#page=page; return page;
  }
}
type Frame={kind:string;id:string|null;data:string};
export async function* readFrames(stream:ReadableStream<Uint8Array>):AsyncGenerator<Frame> {
  const reader=stream.getReader(), decoder=new TextDecoder("utf-8",{fatal:true});
  let lineBuffer="", kind="message",id:string|null=null, data:string[]=[];
  let size=0;
  const limit=128*1024*1024;
  try {
    for(;;) {
      const item=await reader.read();
      if(item.done) { lineBuffer+=decoder.decode(); if(lineBuffer||data.length)throw invalid(); return; }
      lineBuffer+=decoder.decode(item.value,{stream:true});
      if(lineBuffer.length>limit)throw invalid();
      let newline:number;
      while((newline=lineBuffer.indexOf("\n"))>=0) {
        let line=lineBuffer.slice(0,newline);lineBuffer=lineBuffer.slice(newline+1);
        if(line.endsWith("\r"))line=line.slice(0,-1);
        if(!line) {
          if(data.length)yield {kind,id,data:data.join("\n")};
          kind="message";id=null;data=[];size=0;continue;
        }
        if(line.startsWith(":"))continue;
        const split=line.indexOf(":");const field=split<0?line:line.slice(0,split);let value=split<0?"":line.slice(split+1);if(value.startsWith(" "))value=value.slice(1);
        if(field==="event")kind=value;
        else if(field==="id")id=value;
        else if(field==="data") { size+=value.length+1;if(size>limit)throw invalid();data.push(value); }
      }
    }
  } finally { await reader.cancel().catch(()=>{}); reader.releaseLock(); }
}
export type RunUpdate={source:"stream"|"poll";page:EventPage};
function pause(ms:number,signal:AbortSignal):Promise<void> {
  return new Promise((resolve,reject)=>{
    if(signal.aborted){reject(signal.reason);return;}
    const abort=()=>{clearTimeout(timer);reject(signal.reason);};
    const timer=setTimeout(()=>{signal.removeEventListener("abort",abort);resolve();},ms);
    signal.addEventListener("abort",abort,{once:true});
  });
}
function retryable(error:unknown):boolean {
  return !(error instanceof ApiFailure)||error.code==="transport_unavailable"||error.code==="unavailable"||(error.status===503&&error.code!=="not_found"&&error.code!=="invalid_cursor");
}
// One stream at a time; one reconnect, then a bounded number of read-only polls.
// Resume with the same accumulator after the caller explicitly requests more observation.
export async function* observeRun(api:PlanForgeApi, state:EventAccumulator, signal:AbortSignal, options:{pollMs?:number;maxPolls?:number;onStatus?:(status:"connecting"|"reconnecting"|"polling")=>void}={}):AsyncGenerator<RunUpdate> {
  if(state.page&&settled(state.page))return;
  for(let attempt=0;attempt<2&&!signal.aborted;attempt++){
    try {
      options.onStatus?.(attempt===0?"connecting":"reconnecting");
      const stream=await api.stream(state.runId,state.cursor,signal);
      for await(const frame of readFrames(stream)){
        if(signal.aborted)return;
        let value:unknown;try{value=JSON.parse(frame.data);}catch{throw invalid();}
        if(frame.kind==="unavailable")throw safeApiError(value,503);
        if(frame.kind!=="page"||!eventPage(value)||frame.id!==String(value.cursor))throw invalid();
        const page=state.append(value);yield {source:"stream",page};
        if(settled(page))return;
      }
    } catch(error) { if(signal.aborted)return;if(!retryable(error))throw error; }
    if(attempt===0)await pause(250,signal).catch(()=>{});
  }
  if(!signal.aborted)options.onStatus?.("polling");
  const maxPolls=Math.min(120,Math.max(1,options.maxPolls??60)), interval=Math.max(100,options.pollMs??500);
  for(let i=0;i<maxPolls&&!signal.aborted;i++){
    try {
      const received=await api.events(state.runId,state.cursor,signal);
      if(signal.aborted)return;
      const page=state.append(received);
      yield {source:"poll",page};if(settled(page))return;
      if(page.more)continue;
    } catch(error) { if(signal.aborted)return;if(!retryable(error))throw error; }
    await pause(interval,signal).catch(()=>{});
  }
  if(!signal.aborted)throw new ApiFailure(0,"observation_paused","Observation paused. Resume from the last verified cursor.");
}
