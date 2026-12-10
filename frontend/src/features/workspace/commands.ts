import {ApiFailure,newSubmissionId,PlanForgeApi} from "../../api/client.ts";
import type {CreateProject,Start,Accepted,ProjectOperation,ProjectDetails,RunSummary,RunDetails,WorkspaceLimits} from "../../api/generated.ts";
import type {WorkspaceInfo} from "../../api/client.ts";
import {conforms} from "../../api/validation.ts";
import {schemas} from "../../api/generated.ts";

export type PlanningDraft=Omit<Start,"submission_id">;
type Intent={kind:"start";body:Start}|{kind:"create";body:CreateProject};
type Reconciliation={idle:boolean;project:ProjectDetails|null;runs:RunSummary[];journal:RunDetails|null;observed:boolean};
export type CommandState=
  |{phase:"idle"}
  |{phase:"pending";kind:Intent["kind"]}
  |{phase:"accepted";run:Accepted;projectId:string|null}
  |{phase:"operation";operation:ProjectOperation}
  |{phase:"rejected";message:string}
  |{phase:"unknown";kind:Intent["kind"];message:string;operation?:ProjectOperation;reconciliation:Reconciliation|null;checking:boolean};

export function planningBody(input:{request:string;hours:string;critic:boolean;interactive:boolean;capture:"detailed"|"metadata";projectId:string|null},limits:WorkspaceLimits):PlanningDraft|null {
  const request=input.request,capacity_hours=Number(input.hours);
  if(!request.trim()||Array.from(request).length>Math.min(limits.max_input_chars,32000)||!input.hours.trim()||!Number.isFinite(capacity_hours)||capacity_hours<=0||
    (Number.isInteger(capacity_hours)&&!Number.isSafeInteger(capacity_hours))||
    (limits.capture_mode==="metadata"&&input.capture!=="metadata")||
    (input.projectId!==null&&!/^[A-Za-z0-9_-]{1,64}$/.test(input.projectId)))return null;
  const body:PlanningDraft={request,capacity_hours,critic_enabled:input.critic,interactive:input.projectId===null&&input.interactive,capture_mode:input.capture,project_id:input.projectId};
  return conforms(schemas.Start,{...body,submission_id:"0".repeat(32)})?body:null;
}
export function createBody(id:string,name:string,capture:"detailed"|"metadata",limits:WorkspaceLimits):CreateProject|null {
  const body={project_id:id,name:name.trim(),capture_mode:capture};
  if(!body.name||/[\p{C}\p{Zl}\p{Zp}]/u.test(body.name)||(limits.capture_mode==="metadata"&&capture!=="metadata"))return null;
  return conforms(schemas.CreateProject,body)?body:null;
}
export function errorMessage(error:unknown):string {return error instanceof ApiFailure?error.message:"Local operation unavailable.";}
export function blocked(state:CommandState):boolean {return state.phase==="pending"||state.phase==="unknown";}
export class WorkspaceCommands {
  readonly api:PlanForgeApi;
  #state:CommandState={phase:"idle"};
  #intent:Intent|null=null;
  #listeners=new Set<()=>void>();
  #id:()=>string;
  constructor(api:PlanForgeApi,idFactory=newSubmissionId){this.api=api;this.#id=idFactory;}
  snapshot=()=>this.#state;
  subscribe=(fn:()=>void)=>{this.#listeners.add(fn);return ()=>{this.#listeners.delete(fn);};};
  #set(state:CommandState){this.#state=state;for(const listener of this.#listeners)listener();}
  // Claim the local command slot synchronously, before any async read or dispatch.
  start(draft:PlanningDraft):Promise<void> {
    if(blocked(this.#state)||this.#state.phase==="accepted")return Promise.resolve();
    const intent:Intent={kind:"start",body:{...draft,submission_id:this.#id()}};
    return this.#execute(intent,false);
  }
  create(body:CreateProject):Promise<void> {
    if(blocked(this.#state)||this.#state.phase==="operation")return Promise.resolve();
    return this.#execute({kind:"create",body:{...body}},false);
  }
  async #execute(intent:Intent,replay:boolean):Promise<void> {
    this.#intent=intent;this.#set({phase:"pending",kind:intent.kind});
    let dispatched=false;
    try {
      const info=await this.api.workspace();
      if(intent.kind==="start"&&!info.provider_ready)throw new ApiFailure(0,"provider_unavailable","Configure the supported local provider before starting.");
      if(intent.kind==="create"&&!info.idle)throw new ApiFailure(0,"busy","Project creation requires an idle workspace.");
      dispatched=true;
      if(intent.kind==="start"){
        const run=await this.api.start(intent.body);
        this.#intent=null;this.#set({phase:"accepted",run,projectId:intent.body.project_id??null});
      }else{
        const operation=await this.api.createProject(intent.body);
        if(operation.status==="unknown"){this.#set({phase:"unknown",kind:"create",operation,message:"Project creation outcome is unknown. Inspect the exact project and journal before another command.",reconciliation:null,checking:false});return;}
        this.#intent=null;this.#set({phase:"operation",operation});
      }
    }catch(error){
      if(replay||(dispatched&&(!(error instanceof ApiFailure)||error.outcomeUnknown))){
        this.#set({phase:"unknown",kind:intent.kind,message:"Command outcome may be unknown. Inspect retained records before another action.",reconciliation:null,checking:false});
      }else{this.#intent=null;this.#set({phase:"rejected",message:errorMessage(error)});}
    }
  }
  async reconcile():Promise<void>{
    const state=this.#state,intent=this.#intent;
    if(state.phase!=="unknown"||state.checking||!intent)return;
    this.#set({...state,checking:true,reconciliation:null});
    try{
      const info:WorkspaceInfo=await this.api.workspace();
      const id=intent.body.project_id??null;
      const runs=await this.api.runs({limit:20,...(id?{project_id:id}:{})});
      let project:ProjectDetails|null=null,journal:RunDetails|null=null;
      if(intent.kind==="create"){
        try{project=await this.api.project(intent.body.project_id);}catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
      }
      if(state.operation){
        try{
          journal=await this.api.run(state.operation.journal_run_id);
          if(journal.run.project_id!==state.operation.project_id)throw new ApiFailure(0,"identity_mismatch","Operation journal identity mismatch.");
        }catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
      }
      this.#set({...state,checking:false,reconciliation:{idle:info.idle,project,runs,journal,observed:true}});
    }catch(error){this.#set({...state,checking:false,reconciliation:null,message:"Reconciliation unavailable. "+errorMessage(error)});}
  }
  retrySameStart():Promise<void>{
    const state=this.#state,intent=this.#intent;
    if(state.phase!=="unknown"||state.checking||!state.reconciliation?.observed||!intent||intent.kind!=="start")return Promise.resolve();
    return this.#execute(intent,true);
  }
  acknowledgeUnknown():void{
    if(this.#state.phase!=="unknown"||this.#state.checking||!this.#state.reconciliation?.idle)return;
    this.#intent=null;this.#set({phase:"idle"});
  }
  dismiss():void{if(!blocked(this.#state))this.#set({phase:"idle"});}
}
