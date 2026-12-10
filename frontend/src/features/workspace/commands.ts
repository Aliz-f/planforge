import {ApiFailure,newSubmissionId,PlanForgeApi} from "../../api/client.ts";
import type {CreateProject,Start,Accepted,ProjectOperation,ProjectDetails,RunSummary,RunDetails,WorkspaceLimits,Answer,JournalDelete,JournalPurge} from "../../api/generated.ts";
import type {WorkspaceInfo} from "../../api/client.ts";
import {conforms} from "../../api/validation.ts";
import {schemas} from "../../api/generated.ts";

export type PlanningDraft=Omit<Start,"submission_id">;
type Target={runId:string;projectId:string|null};
type Intent={kind:"start";body:Start}|{kind:"create";body:CreateProject}|{kind:"answer";target:Target;body:Answer;questions:string[]}|{kind:"retry";target:Target;body:Start}|{kind:"cancel";target:Target}|{kind:"save";target:Target;expectedRevision:number}|{kind:"delete";target:Target}|{kind:"purge"};
const unsuccessful=new Set(["incomplete","failed","timed_out","cancelled","interrupted"]);
export function clarificationQuestions(detail:RunDetails):string[] {
  const questions=detail.result?.clarification_questions;
  return detail.control?.session_state==="waiting_for_input"&&!detail.live_pending&&!detail.successor_run_id&&detail.run.project_id===null&&detail.run.settings_snapshot.operation==null&&questions&&questions.length>0&&questions.length<=3?questions.slice():[];
}
export function canCancel(detail:RunDetails):boolean {
  return !detail.successor_run_id&&detail.run.settings_snapshot.operation==null&&!!detail.control&&
    ((detail.live_pending&&["queued","running"].includes(detail.run.state))||detail.control.session_state==="waiting_for_input");
}
export function canRetry(detail:RunDetails):boolean {
  return !detail.successor_run_id&&detail.run.settings_snapshot.operation==null&&!!detail.control&&!detail.live_pending&&!detail.operation_settlement_unknown&&
    detail.control.session_state!=="waiting_for_input"&&unsuccessful.has(detail.run.state);
}
export function canSave(detail:RunDetails,current:ProjectDetails|null):boolean{
  const result=detail.result,revision=result?.base_revision;
  return !!current&&detail.run.settings_snapshot.operation==null&&detail.save_available&&detail.workspace_idle&&!detail.live_pending&&!detail.operation_settlement_unknown&&!detail.successor_run_id&&detail.run.state==="completed"&&detail.run.project_id!==null&&detail.run.project_id===current.id&&result?.project_id===current.id&&result.status==="complete"&&result.validation.valid===true&&typeof revision==="number"&&Number.isSafeInteger(revision)&&revision>=0&&revision<Number.MAX_SAFE_INTEGER&&revision===current.revision&&(!result.critic_requested||result.critic_review?.verdict==="approve");
}
export function canDeleteJournal(detail:RunDetails):boolean{
  return detail.workspace_idle&&!detail.live_pending&&!detail.operation_settlement_unknown&&!detail.save_available&&
    ["completed","incomplete","failed","timed_out","cancelled","interrupted"].includes(detail.run.state)&&detail.run.ended_at!==null&&
    !["waiting_for_input","recovering"].includes(detail.control?.session_state??"");
}
export function answerBody(answers:string[],questions:string[],max=1000):boolean {
  return questions.length>0&&questions.length<=3&&answers.length===questions.length&&answers.every(v=>!!v.trim()&&Array.from(v).length<=Math.min(max,1000)&&!/[\p{C}\p{Zl}\p{Zp}]/u.test(v))&&conforms(schemas.Answer,{answers,submission_id:"0".repeat(32)});
}
function targetOf(intent:Intent):Target|null{return "target" in intent?intent.target:null;}
function projectOf(intent:Intent):string|null{return "target" in intent?intent.target.projectId:"body" in intent?intent.body.project_id??null:null;}
type Reconciliation={idle:boolean;project:ProjectDetails|null;runs:RunSummary[];journal:RunDetails|null;target:RunDetails|null;revision?:ProjectDetails|null;targetAbsent?:boolean;journalHealth?:WorkspaceInfo["journal"];observed:boolean};
export type CommandState=
  |{phase:"idle"}
  |{phase:"pending";kind:Intent["kind"]}
  |{phase:"accepted";run:Accepted;projectId:string|null}
  |{phase:"operation";operation:ProjectOperation}
  |{phase:"control";run:RunDetails}
  |{phase:"maintenance";result:JournalDelete|JournalPurge}
  |{phase:"rejected";message:string}
  |{phase:"unknown";kind:Intent["kind"];message:string;operation?:ProjectOperation;target?:Target;reconciliation:Reconciliation|null;checking:boolean};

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
// An admission notice is not authority: only the exact admitted run may replace it with a save command.
export function saveSlotAvailable(state:CommandState,target:Target):boolean {
  return state.phase==="idle"||(state.phase==="accepted"&&target.projectId!==null&&state.projectId===target.projectId&&state.run.run_id===target.runId);
}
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
  answer(target:Target,questions:string[],answers:string[]):Promise<void>{
    if(blocked(this.#state)||this.#state.phase==="accepted"||!answerBody(answers,questions))return Promise.resolve();
    return this.#execute({kind:"answer",target:{...target},questions:questions.slice(),body:{answers:answers.slice(),submission_id:this.#id()}},false);
  }
  retry(target:Target,draft:PlanningDraft):Promise<void>{
    if(blocked(this.#state)||this.#state.phase==="accepted"||(draft.project_id??null)!==target.projectId)return Promise.resolve();
    return this.#execute({kind:"retry",target:{...target},body:{...draft,submission_id:this.#id()}},false);
  }
  cancel(target:Target):Promise<void>{
    if(blocked(this.#state)||this.#state.phase==="control")return Promise.resolve();
    return this.#execute({kind:"cancel",target:{...target}},false);
  }
  save(target:Target,expectedRevision:number,approved:boolean):Promise<void>{
    if(approved!==true||!target.projectId||!Number.isSafeInteger(expectedRevision)||expectedRevision<0||expectedRevision>=Number.MAX_SAFE_INTEGER||!saveSlotAvailable(this.#state,target))return Promise.resolve();
    return this.#execute({kind:"save",target:{...target},expectedRevision},false);
  }
  deleteJournal(target:Target,confirmation:string):Promise<void>{
    if(this.#state.phase!=="idle"||!(/^[A-Za-z0-9_-]{1,64}$/.test(target.runId))||confirmation!==target.runId)return Promise.resolve();
    return this.#execute({kind:"delete",target:{...target}},false);
  }
  purgeJournal(confirmation:string):Promise<void>{
    if(this.#state.phase!=="idle"||confirmation!=="PURGE")return Promise.resolve();
    return this.#execute({kind:"purge"},false);
  }
  async #exact(target:Target):Promise<RunDetails>{
    const detail=await this.api.run(target.runId);
    if(detail.run.run_id!==target.runId||detail.run.project_id!==target.projectId)throw new ApiFailure(0,"identity_mismatch","Exact run context mismatch.");
    return detail;
  }
  async #execute(intent:Intent,replay:boolean):Promise<void> {
    this.#intent=intent;this.#set({phase:"pending",kind:intent.kind});
    let dispatched=false;
    try {
      const info=await this.api.workspace();
      if(["start","retry","answer"].includes(intent.kind)&&!info.provider_ready)throw new ApiFailure(0,"provider_unavailable","Configure the supported local provider before starting.");
      if(["create","save","delete","purge"].includes(intent.kind)&&!info.idle)throw new ApiFailure(0,"busy","Mutation requires an idle workspace.");
      if("target" in intent){
        const detail=await this.#exact(intent.target);
        if(!replay){
          if(intent.kind==="save"){
            const current=await this.api.project(intent.target.projectId!);
            if(!canSave(detail,current)||detail.result?.base_revision!==intent.expectedRevision)throw new ApiFailure(0,"not_authorized","The exact live save receipt or current revision is no longer eligible. Refresh and inspect the actual record.");
          }
          if(intent.kind==="delete"&&!canDeleteJournal(detail))throw new ApiFailure(0,"not_deletable","Exact journal record is not an eligible settled terminal record. Refresh and inspect its actual state.");
          if(intent.kind==="cancel"&&!canCancel(detail))throw new ApiFailure(0,"not_cancellable","Exact run is not currently cancellable. Inspect its actual state.");
          if(intent.kind==="retry"&&(!canRetry(detail)||(intent.body.project_id??null)!==detail.run.project_id))throw new ApiFailure(0,"not_retryable","Exact run is not a finished unsuccessful planning session.");
          if(intent.kind==="answer"&&(JSON.stringify(clarificationQuestions(detail))!==JSON.stringify(intent.questions)||!answerBody(intent.body.answers,intent.questions,info.limits.max_clarification_answer_chars)))throw new ApiFailure(0,"stale_clarification","Clarification questions changed or are no longer available.");
        }
      }
      dispatched=true;
      if(intent.kind==="start"||intent.kind==="answer"||intent.kind==="retry"){
        const run=intent.kind==="start"?await this.api.start(intent.body):intent.kind==="answer"?await this.api.answer(intent.target.runId,intent.body):await this.api.retry(intent.target.runId,intent.body);
        this.#intent=null;this.#set({phase:"accepted",run,projectId:projectOf(intent)});
      }else if(intent.kind==="cancel"){
        const result=await this.api.cancel(intent.target.runId,{approved:true});
        if(result.run.project_id!==intent.target.projectId)throw new ApiFailure(0,"identity_mismatch","Cancellation result identity mismatch.",true);
        this.#intent=null;this.#set({phase:"control",run:result});
      }else if(intent.kind==="delete"||intent.kind==="purge"){
        const result=intent.kind==="delete"?await this.api.deleteJournal(intent.target.runId,{confirmation:intent.target.runId}):await this.api.purge({confirmation:"PURGE"});
        if((intent.kind==="delete"&&(result.operation!=="delete"||result.run_id!==intent.target.runId))||(intent.kind==="purge"&&(result.operation!=="purge"||!Number.isSafeInteger(result.removed)||result.removed<0)))throw new ApiFailure(0,"identity_mismatch","Journal maintenance response mismatch.",true);
        this.#intent=null;this.#set({phase:"maintenance",result});
      }else{
        const operation=intent.kind==="save"?await this.api.save(intent.target.runId,{approved:true}):await this.api.createProject(intent.body);
        if(intent.kind==="save"&&(operation.project_id!==intent.target.projectId||(operation.status==="committed"&&operation.revision!==intent.expectedRevision+1)))throw new ApiFailure(0,"identity_mismatch","Save operation returned inconsistent identity.",true);
        if(operation.status==="unknown"){this.#set({phase:"unknown",kind:intent.kind,...(intent.kind==="save"?{target:intent.target}:{}),operation,message:"Project operation outcome is unknown. Inspect the exact project and journal before another command.",reconciliation:null,checking:false});return;}
        this.#intent=null;this.#set({phase:"operation",operation});
      }
    }catch(error){
      if(replay||(dispatched&&(!(error instanceof ApiFailure)||error.outcomeUnknown))){
        this.#set({phase:"unknown",kind:intent.kind,...(targetOf(intent)?{target:targetOf(intent)!}:{}),message:"Command outcome may be unknown. Inspect retained records before another action.",reconciliation:null,checking:false});
      }else{this.#intent=null;this.#set({phase:"rejected",message:errorMessage(error)});}
    }
  }
  async reconcile():Promise<void>{
    const state=this.#state,intent=this.#intent;
    if(state.phase!=="unknown"||state.checking||!intent)return;
    this.#set({...state,checking:true,reconciliation:null});
    try{
      const info:WorkspaceInfo=await this.api.workspace();
      const id=projectOf(intent);
      const runs=await this.api.runs({limit:20,...(id?{project_id:id}:{})});
      let project:ProjectDetails|null=null,journal:RunDetails|null=null,target:RunDetails|null=null;
      const exact=targetOf(intent);
      let targetAbsent=false;
      if(exact){try{target=await this.#exact(exact);}catch(error){if(intent.kind!=="delete"||!(error instanceof ApiFailure)||error.status!==404)throw error;targetAbsent=true;}}
      let revision:ProjectDetails|null|undefined;
      if(intent.kind==="save"){
        try{project=await this.api.project(intent.target.projectId!);}catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
        try{revision=await this.api.revision(intent.target.projectId!,intent.expectedRevision+1);}catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;revision=null;}
      }
      if(intent.kind==="create"){
        try{project=await this.api.project(intent.body.project_id);}catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
      }
      if(state.operation){
        try{
          journal=await this.api.run(state.operation.journal_run_id);
          if(journal.run.project_id!==state.operation.project_id)throw new ApiFailure(0,"identity_mismatch","Operation journal identity mismatch.");
        }catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
      }
      this.#set({...state,checking:false,reconciliation:{idle:info.idle,project,runs,journal,target,...(intent.kind==="save"?{revision}:{}),...(intent.kind==="delete"?{targetAbsent}:{}),...(["delete","purge"].includes(intent.kind)?{journalHealth:info.journal}:{}),observed:true}});
    }catch(error){this.#set({...state,checking:false,reconciliation:null,message:"Reconciliation unavailable. "+errorMessage(error)});}
  }
  retrySameStart():Promise<void>{
    const state=this.#state,intent=this.#intent;
    if(state.phase!=="unknown"||state.checking||!state.reconciliation?.observed||!intent||!["start","answer","retry"].includes(intent.kind))return Promise.resolve();
    return this.#execute(intent,true);
  }
  acknowledgeUnknown():void{
    if(this.#state.phase!=="unknown"||this.#state.checking||!this.#state.reconciliation?.idle)return;
    this.#intent=null;this.#set({phase:"idle"});
  }
  dismiss():void{if(!blocked(this.#state))this.#set({phase:"idle"});}
}
