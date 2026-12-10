import { operations, schemas } from "./generated.ts";
import type { Operations, OperationKey, WorkspaceStatus, Start, Answer, Consent, CreateProject, Purge, Delete, RunSummary, ProjectSummary, RunDetails, ProjectDetails, RecordedResult, ProjectOperation, EventPage, Accepted, JournalDelete, JournalPurge, Health } from "./generated.ts";
import { conforms, isObject } from "./validation.ts";
import type { ContractSchema } from "./validation.ts";

export type WorkspaceInfo=Omit<WorkspaceStatus,"csrf_token">;
export type RunQuery=Operations["GET /api/v1/runs"]["query"];
export type ProjectQuery=Operations["GET /api/v1/projects"]["query"];
export type ExportFormat=NonNullable<Operations["GET /api/v1/runs/{run_id}/export"]["query"]["format"]>;
type Spec={method:string;path:string;status:number;mode:string;pathParams:ContractSchema;query:ContractSchema;body?:ContractSchema;response?:ContractSchema};
export class ApiFailure extends Error {
  readonly status: number;
  readonly code: string;
  readonly outcomeUnknown: boolean;
  constructor(status: number,code: string,message: string,outcomeUnknown=false) {
    super(message); this.name="ApiFailure"; this.status=status; this.code=code; this.outcomeUnknown=outcomeUnknown;
  }
}
const protocolError=(write=false)=>new ApiFailure(0,"invalid_response","Invalid or incomplete response from the local service.",write);
const inputError=()=>new ApiFailure(0,"invalid_request","Invalid local request.");
const unavailable=(write:boolean)=>new ApiFailure(0,"transport_unavailable",write?"Command outcome may be unknown. Inspect the actual record before another action.":"Local service is unavailable.",write);
const LIMIT=128*1024*1024;

export async function readText(response: Response, max=LIMIT): Promise<string> {
  if(!response.body) return "";
  const reader=response.body.getReader(), decoder=new TextDecoder("utf-8",{fatal:true});
  const chunks:string[]=[]; let bytes=0;
  try {
    for(;;) {
      const item=await reader.read(); if(item.done) break;
      bytes+=item.value.byteLength; if(bytes>max) throw protocolError();
      chunks.push(decoder.decode(item.value,{stream:true}));
    }
    chunks.push(decoder.decode());
    return chunks.join("");
  } finally { await reader.cancel().catch(()=>{}); reader.releaseLock(); }
}
export function safeApiError(value:unknown,status:number,write=false): ApiFailure {
  if(isObject(value)&&isObject(value.error)&&typeof value.error.code==="string"&&/^[a-z0-9_-]{1,80}$/.test(value.error.code)&&typeof value.error.message==="string"&&value.error.message.length<=500) {
    return new ApiFailure(status,value.error.code,value.error.message,write&&status>=500);
  }
  return new ApiFailure(status,"http_error","Local service rejected or could not complete the request.",write&&status>=500);
}
export function newSubmissionId():string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
}
export class PlanForgeApi {
  #csrf: string | null=null;
  #authorizationEpoch=0;
  #workspaceSequence=0;
  #authorizedSequence=0;
  #fetch: typeof fetch;
  constructor(fetcher:typeof fetch=globalThis.fetch.bind(globalThis)) { this.#fetch=fetcher; }
  async #call<K extends OperationKey>(key:K,path:Operations[K]["path"],query:Operations[K]["query"],body?:Operations[K]["body"],signal?:AbortSignal):Promise<Operations[K]["response"]> {
    const spec:Spec=operations[key];
    const write=spec.method==="POST";
    if(!conforms(spec.pathParams,path)||!conforms(spec.query,query)||(spec.body&&!conforms(spec.body,body))) throw inputError();
    const pathValues=path as Record<string,string|number>;
    let url=spec.path.replace(/\{([^}]+)\}/g,(_,name:string)=>encodeURIComponent(String(pathValues[name])));
    const qs=new URLSearchParams();
    for(const [name,value] of Object.entries(query)) if(value!==undefined&&value!==null) qs.set(name,String(value));
    if(qs.size) url+="?"+qs.toString();
    const headers:Record<string,string>={Accept:spec.mode==="stream"?"text/event-stream":spec.mode==="export"?"application/json, application/x-ndjson":"application/json"};
    if(write) {
      if(!this.#csrf) throw new ApiFailure(0,"csrf_required","Read workspace status before submitting a command.");
      headers["Content-Type"]="application/json"; headers["X-PlanForge-CSRF"]=this.#csrf;
    }
    const timeout=spec.mode==="stream"?signal:signal?AbortSignal.any([signal,AbortSignal.timeout(write?45000:15000)]):AbortSignal.timeout(write?45000:15000);
    try {
      const response=await this.#fetch(url,{method:spec.method,headers,body:write?JSON.stringify(body):undefined,signal:timeout,cache:"no-store",credentials:"same-origin",redirect:"error",referrerPolicy:"no-referrer"});
      const media=(response.headers.get("content-type")??"").split(";")[0].trim().toLowerCase();
      if(response.status!==spec.status) {
        let value:unknown; if(media==="application/json") { try { value=JSON.parse(await readText(response,65536)); } catch { /* do not display raw body */ } }
        else await response.body?.cancel().catch(()=>{});
        throw response.ok?protocolError(write):safeApiError(value,response.status,write);
      }
      if(spec.mode==="stream") {
        if(media!=="text/event-stream"||!response.body) { await response.body?.cancel(); throw protocolError(); }
        return response.body as Operations[K]["response"];
      }
      if(spec.mode==="export") {
        const format=(query as {format?:ExportFormat}).format;
        if(media!==(format==="jsonl"?"application/x-ndjson":"application/json")) { await response.body?.cancel(); throw protocolError(); }
        const text=await readText(response);
        return new Blob([text],{type:media}) as Operations[K]["response"];
      }
      if(media!=="application/json") { await response.body?.cancel(); throw protocolError(write); }
      let value:unknown;
      try { value=JSON.parse(await readText(response)); } catch { throw protocolError(write); }
      if(!spec.response||!conforms(spec.response,value)) throw protocolError(write);
      return value as Operations[K]["response"];
    } catch (error) {
      if(error instanceof ApiFailure) throw error;
      throw unavailable(write);
    }
  }
  health(signal?:AbortSignal):Promise<Health> { return this.#call("GET /health",{},{},undefined,signal); }
  async workspace(signal?:AbortSignal):Promise<WorkspaceInfo> {
    const epoch=this.#authorizationEpoch,sequence=++this.#workspaceSequence;
    const {csrf_token,...info}=await this.#call("GET /api/v1/workspace",{},{},undefined,signal);
    if(!csrf_token||!/^[A-Za-z0-9_-]{16,256}$/.test(csrf_token)) throw protocolError();
    // Read-only refreshes may overlap explicit commands. An in-flight or
    // failed refresh must not erase the last verified token, and an older
    // response must never replace a newer token or undo an explicit clear.
    if(epoch===this.#authorizationEpoch&&sequence>this.#authorizedSequence){
      this.#csrf=csrf_token;this.#authorizedSequence=sequence;
    }
    return info;
  }
  clearAuthorization():void { this.#authorizationEpoch++;this.#csrf=null; }
  runs(query:RunQuery={},signal?:AbortSignal):Promise<RunSummary[]> { return this.#call("GET /api/v1/runs",{},query,undefined,signal); }
  async run(id:string,signal?:AbortSignal):Promise<RunDetails> {
    const value=await this.#call("GET /api/v1/runs/{run_id}",{run_id:id},{},undefined,signal);
    if(value.run.run_id!==id) throw protocolError(); return value;
  }
  async events(id:string,after_seq=0,signal?:AbortSignal):Promise<EventPage> {
    const value=await this.#call("GET /api/v1/runs/{run_id}/events",{run_id:id},{after_seq},undefined,signal);
    if(value.run.run_id!==id) throw protocolError(); return value;
  }
  stream(id:string,after_seq:number,signal:AbortSignal):Promise<ReadableStream<Uint8Array>> { return this.#call("GET /api/v1/runs/{run_id}/stream",{run_id:id},{after_seq},undefined,signal); }
  async recorded(id:string,signal?:AbortSignal):Promise<RecordedResult> {
    const value=await this.#call("GET /api/v1/runs/{run_id}/recorded-result",{run_id:id},{},undefined,signal);
    if(value.run.run_id!==id||value.artifact.run_id!==id) throw protocolError(); return value;
  }
  exportJournal(id:string,format:ExportFormat,signal?:AbortSignal):Promise<Blob> { return this.#call("GET /api/v1/runs/{run_id}/export",{run_id:id},{format},undefined,signal); }
  projects(query:ProjectQuery={},signal?:AbortSignal):Promise<ProjectSummary[]> { return this.#call("GET /api/v1/projects",{},query,undefined,signal); }
  async project(id:string,signal?:AbortSignal):Promise<ProjectDetails> {
    const value=await this.#call("GET /api/v1/projects/{project_id}",{project_id:id},{},undefined,signal);
    if(value.id!==id) throw protocolError(); return value;
  }
  async revision(id:string,revision:number,signal?:AbortSignal):Promise<ProjectDetails> {
    const value=await this.#call("GET /api/v1/projects/{project_id}/revisions/{revision}",{project_id:id,revision},{},undefined,signal);
    if(value.id!==id||value.revision!==revision) throw protocolError(); return value;
  }
  async start(body:Start):Promise<Accepted> {
    const result=await this.#call("POST /api/v1/runs",{},{},body);
    if(!isAccepted(result))throw protocolError(true);return result;
  }
  async answer(id:string,body:Answer):Promise<Accepted> {
    const result=await this.#call("POST /api/v1/runs/{run_id}/answer",{run_id:id},{},body);
    if(!isAccepted(result))throw protocolError(true);return result;
  }
  async retry(id:string,body:Start):Promise<Accepted> {
    const result=await this.#call("POST /api/v1/runs/{run_id}/retry",{run_id:id},{},body);
    if(!isAccepted(result))throw protocolError(true);return result;
  }
  async cancel(id:string,body:Consent):Promise<RunDetails> {
    const result=await this.#call("POST /api/v1/runs/{run_id}/cancel",{run_id:id},{},body);
    if(result.run.run_id!==id) throw protocolError(true); return result;
  }
  async createProject(body:CreateProject):Promise<ProjectOperation> {
    const result=await this.#call("POST /api/v1/projects",{},{},body);
    if(result.project_id!==body.project_id||result.operation!=="create_project") throw protocolError(true); return result;
  }
  async save(id:string,body:Consent):Promise<ProjectOperation> {
    const result=await this.#call("POST /api/v1/runs/{run_id}/save",{run_id:id},{},body);
    if(result.operation!=="save_project_plan") throw protocolError(true); return result;
  }
  purge(body:Purge):Promise<JournalPurge> { return this.#call("POST /api/v1/journal/purge",{},{},body); }
  async deleteJournal(id:string,body:Delete):Promise<JournalDelete> {
    if(body.confirmation!==id) throw inputError();
    const result=await this.#call("POST /api/v1/journal/{run_id}/delete",{run_id:id},{},body);
    if(result.run_id!==id) throw protocolError(true); return result;
  }
}
export function isAccepted(value:unknown):value is Accepted { return conforms(schemas.Accepted,value)&&isObject(value)&&value.accepted===true&&typeof value.run_id==="string"&&/^[A-Za-z0-9_-]{1,64}$/.test(value.run_id); }
