import type {PlanResult,ProjectDetails,RunDetails,RecordedResult,Task,PlanningAnalysis,Requirement,Architecture,DeferredRequirement,RetrievedChunk} from "../../api/generated.ts";
import {schemas} from "../../api/generated.ts";
import {conforms,isObject} from "../../api/validation.ts";

export type Source="live"|"recorded"|"saved";
export type Roadmap={source:Source;projectId:string|null;runId:string|null;revision:number|null;name:string|null;tasks:Task[];requirements:Requirement[];architecture:Architecture|null;assumptions:string[];decisions:string[];deferred:DeferredRequirement[];sources:RetrievedChunk[];capacity:number|null;analysis:PlanningAnalysis|null;result:PlanResult|null;snapshot:ProjectDetails|null;redactions:number;omissions:number};
export function revisionNumber(raw:unknown):number|null{
  if(typeof raw!=="string"||!/^(0|[1-9][0-9]*)$/.test(raw))return null;
  const n=Number(raw);return Number.isSafeInteger(n)&&n>=0?n:null;
}
export function completeResult(result:PlanResult|null,projectId:string|null):result is PlanResult{
  return !!result&&result.status==="complete"&&result.validation.valid===true&&result.project_id===projectId&&
    result.tasks.length>0&&result.architecture!==null&&(!result.critic_requested||result.critic_review?.verdict==="approve");
}
export function liveRoadmap(detail:RunDetails):Roadmap|null{
  if(detail.run.settings_snapshot.operation!=null||detail.run.state!=="completed"||detail.live_pending||detail.operation_settlement_unknown||!completeResult(detail.result,detail.run.project_id))return null;
  return fromResult(detail.result,detail.run.run_id,"live",0,0);
}
export function recordedRoadmap(value:RecordedResult,projectId:string|null,runId:string):Roadmap|null{
  const {run,artifact}=value,summary=run.summary;
  const meta=isObject(summary?.metadata)?summary.metadata:summary;
  if(value.provenance!=="recorded"||run.run_id!==runId||run.project_id!==projectId||run.settings_snapshot.operation!=null||run.state!=="completed"||
    artifact.run_id!==runId||artifact.kind!=="plan_result"||artifact.validation_status!=="accepted"||artifact.artifact_id!==meta?.result_artifact_id||
    artifact.omissions!==0||!conforms(schemas.PlanResult,artifact.payload))return null;
  const result=artifact.payload as PlanResult;
  return completeResult(result,projectId)?fromResult(result,runId,"recorded",artifact.redactions,artifact.omissions):null;
}
function fromResult(result:PlanResult,runId:string,source:"live"|"recorded",redactions:number,omissions:number):Roadmap{
  return {source,projectId:result.project_id,runId,revision:result.base_revision??null,name:null,tasks:result.tasks,requirements:result.requirements,architecture:result.architecture,assumptions:result.assumptions,decisions:result.decisions,deferred:result.deferred_requirements,sources:result.knowledge_sources??[],capacity:result.validation.capacity_hours,analysis:result.planning_analysis,result,snapshot:null,redactions,omissions};
}
export function savedRoadmap(row:ProjectDetails):Roadmap{
  return {source:"saved",projectId:row.id,runId:row.run_id,revision:row.revision,name:row.name,tasks:row.tasks,requirements:row.requirements,architecture:row.architecture,assumptions:row.assumptions,decisions:row.decisions,deferred:row.deferred_requirements,sources:row.knowledge_sources,capacity:row.capacity_hours,analysis:savedSchedule(row.tasks,row.capacity_hours),result:null,snapshot:row,redactions:0,omissions:0};
}
// Display-only CPM for immutable saved task snapshots. Use exact decimal integer
// arithmetic (the decimal representation of each JSON number), not float epsilon.
// Backend remains sole authority for validation, accepted result, and saving.
function decimal(n:number):[bigint,number]{
  const [mantissa,exponent="0"]=String(n).toLowerCase().split("e");
  const [whole,fraction=""]=mantissa.split(".");
  return [BigInt(whole+fraction),Number(exponent)-fraction.length];
}
export function savedSchedule(tasks:Task[],capacity:number|null):PlanningAnalysis|null{
  if(!tasks.length||tasks.length>128||capacity===null||!Number.isFinite(capacity)||capacity<=0||tasks.some(t=>!t.id||!Number.isFinite(t.estimated_hours)||t.estimated_hours<=0))return null;
  const byId=new Map(tasks.map(t=>[t.id,t]));
  if(byId.size!==tasks.length||tasks.some(t=>new Set(t.depends_on).size!==t.depends_on.length||t.depends_on.some(d=>!byId.has(d))))return null;
  const parts=[decimal(capacity),...tasks.map(t=>decimal(t.estimated_hours))];
  const exponent=Math.min(...parts.map(p=>p[1]));
  const units=(p:[bigint,number])=>p[0]*10n**BigInt(p[1]-exponent);
  const number=(n:bigint)=>Number(n.toString()+"e"+exponent);
  const cap=units(parts[0]),dur=new Map(tasks.map((t,i)=>[t.id,units(parts[i+1])]));
  const total=[...dur.values()].reduce((a,b)=>a+b,0n);
  if(total>cap||!Number.isFinite(number(total)))return null;
  const starts=new Map<string,bigint>(),finishes=new Map<string,bigint>(),paths=new Map<string,string[]>(),counts=new Map<string,bigint>(),children=new Map(tasks.map(t=>[t.id,[] as string[]]));
  for(const t of tasks)for(const dep of t.depends_on)children.get(dep)!.push(t.id);
  const max=(values:bigint[])=>values.reduce((a,b)=>a>b?a:b,0n);
  const pathCompare=(a:string[],b:string[])=>{for(let i=0;i<Math.min(a.length,b.length);i++){if(a[i]<b[i])return -1;if(a[i]>b[i])return 1;}return a.length-b.length;};
  const pending=new Set(byId.keys()),order:string[]=[];
  while(pending.size){
    const ready=[...pending].filter(id=>byId.get(id)!.depends_on.every(d=>finishes.has(d))).sort();
    if(!ready.length)return null;
    for(const id of ready){
      const deps=byId.get(id)!.depends_on,start=max(deps.map(d=>finishes.get(d)!)),tied=deps.filter(d=>finishes.get(d)===start);
      starts.set(id,start);finishes.set(id,start+dur.get(id)!);
      paths.set(id,[...(tied.map(d=>paths.get(d)!).sort(pathCompare)[0]??[]),id]);
      counts.set(id,tied.length?tied.reduce((n,d)=>n+counts.get(d)!,0n):1n);order.push(id);pending.delete(id);
    }
  }
  const horizon=max([...finishes.values()]),ends=order.filter(id=>finishes.get(id)===horizon),latestStart=new Map<string,bigint>(),latestFinish=new Map<string,bigint>();
  for(const id of [...order].reverse()){
    const ch=children.get(id)!,finish=ch.length?ch.map(c=>latestStart.get(c)!).reduce((a,b)=>a<b?a:b):horizon;
    latestFinish.set(id,finish);latestStart.set(id,finish-dur.get(id)!);
  }
  const rows=order.map(id=>({task_id:id,earliest_start_hours:number(starts.get(id)!),earliest_finish_hours:number(finishes.get(id)!),latest_start_hours:number(latestStart.get(id)!),latest_finish_hours:number(latestFinish.get(id)!),slack_hours:number(latestStart.get(id)!-starts.get(id)!),critical:latestStart.get(id)===starts.get(id)}));
  const groups=new Map<bigint,string[]>();for(const id of order){const at=starts.get(id)!;groups.set(at,[...(groups.get(at)??[]),id]);}
  const count=ends.reduce((n,id)=>n+counts.get(id)!,0n);
  // A number beyond the safe integer range cannot faithfully represent path count.
  if(count>BigInt(Number.MAX_SAFE_INTEGER))return null;
  return {total_effort_hours:number(total),remaining_capacity_hours:number(cap-total),ideal_parallel_hours:number(horizon),critical_path:ends.map(id=>paths.get(id)!).sort(pathCompare)[0],critical_path_count:Number(count),critical_task_ids:rows.filter(r=>r.critical).map(r=>r.task_id),task_schedule:rows,parallel_start_groups:[...groups].filter(([,ids])=>ids.length>1).sort(([a],[b])=>a<b?-1:a>b?1:0).map(([at,ids])=>({start_hours:number(at),task_ids:ids.sort()}))};
}
export function coverage(plan:Pick<Roadmap,"requirements"|"tasks"|"deferred"|"architecture">){
  return plan.requirements.map(r=>{
    const tasks=plan.tasks.filter(t=>t.requirement_ids.includes(r.id)),components=plan.architecture?.components.filter(c=>c.requirement_ids.includes(r.id))??[],deferred=plan.deferred.filter(d=>d.requirement_id===r.id);
    return {requirement:r,tasks,components,deferred,status:tasks.length&&deferred.length?"Conflicting records":tasks.length?"Scheduled":deferred.length?"Deferred":"Unmapped"};
  });
}
export const riskLevels=["low","medium","high"] as const;
export function riskMatrix(risks:PlanResult["risk_register"]){
  return [...riskLevels].reverse().map(likelihood=>({likelihood,counts:riskLevels.map(impact=>({impact,count:risks.filter(r=>r.likelihood===likelihood&&r.impact===impact).length}))}));
}
function canonical(value:unknown):unknown{
  if(Array.isArray(value))return value.map(canonical);
  if(isObject(value))return Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonical(value[k])]));
  return value;
}
const equal=(a:unknown,b:unknown)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
export type Change={field:string;id:string|null;kind:"added"|"removed"|"changed";before:unknown;after:unknown};
type ComparablePlanFields=Pick<ProjectDetails,"requirements"|"tasks"|"knowledge_sources"|"deferred_requirements"|"capacity_hours"|"architecture"|"assumptions"|"decisions">;
export function comparePlanFields(before:ComparablePlanFields,after:ComparablePlanFields):Change[]{
  const changes:Change[]=[];
  for(const field of ["requirements","tasks","knowledge_sources","deferred_requirements"] as const){
    const key=(x:{id?:string;requirement_id?:string})=>x.id??x.requirement_id!;
    const left=new Map(before[field].map(x=>[key(x),x])),right=new Map(after[field].map(x=>[key(x),x]));
    for(const id of [...new Set([...left.keys(),...right.keys()])].sort()){
      const a=left.get(id),b=right.get(id);if(!equal(a,b))changes.push({field,id,kind:a===undefined?"added":b===undefined?"removed":"changed",before:a??null,after:b??null});
    }
  }
  for(const field of ["capacity_hours","architecture","assumptions","decisions"] as const){
    if(!equal(before[field],after[field]))changes.push({field,id:null,kind:"changed",before:before[field],after:after[field]});
  }
  return changes;
}
export function compareRevisions(before:ProjectDetails,after:ProjectDetails):Change[]{
  if(before.id!==after.id||before.revision>=after.revision)throw Error("Exact ordered snapshots of one project required");
  const changes=comparePlanFields(before,after);
  for(const field of ["name","run_id","updated_at","revision"] as const){
    if(!equal(before[field],after[field]))changes.push({field,id:null,kind:"changed",before:before[field],after:after[field]});
  }
  return changes;
}
export function csvCell(value:unknown):string{
  let text=String(value??"");
  // Spreadsheet formula injection (including leading whitespace/control characters).
  if(/^[\s\u0000-\u001f\u007f\ufeff]*[=+\-@]/u.test(text)||/^[\t\r\n]/.test(text))text="'"+text;
  return '"'+text.replace(/"/g,'""')+'"';
}
export function taskCsv(plan:Roadmap):string{
  const header=["id","title","priority","estimated_hours","depends_on","requirement_ids","acceptance_criteria"];
  return [header,...plan.tasks.map(t=>[t.id,t.title,t.priority,t.estimated_hours,t.depends_on.join("; "),t.requirement_ids.join("; "),t.acceptance_criteria.join("; ")])].map(r=>r.map(csvCell).join(",")).join("\r\n")+"\r\n";
}
export function planJson(plan:Roadmap):string{
  return JSON.stringify({provenance:plan.source,project_id:plan.projectId,run_id:plan.runId,revision:plan.revision,redactions:plan.redactions,omissions:plan.omissions,plan:plan.snapshot??plan.result},null,2)+"\n";
}
export function planMarkdown(plan:Roadmap):string{
  const escape=(s:string)=>s.replace(/[\\\x60*_[\]<>#!|]/g,"\\$&").replace(/\r?\n/g," ");
  if(plan.result)return "# PlanForge — "+(plan.source==="live"?"live accepted result":"recorded diagnostic copy")+"\n\nProject: "+escape(plan.projectId??"Standalone")+"; run: "+escape(plan.runId??"Unavailable")+"\n\n"+plan.result.markdown+"\n";
  const lines=["# "+escape(plan.name??"Saved project"),"","Immutable saved revision "+plan.revision+"; linked run "+escape(plan.runId??"None"),"","## Requirements",...plan.requirements.map(r=>"- "+escape(r.id)+" ["+r.priority+"] "+escape(r.description)),"","## Architecture",escape(plan.architecture?.pattern??"Unavailable"),escape(plan.architecture?.rationale??""),...((plan.architecture?.components??[]).map(c=>"- "+escape(c.name)+": "+escape(c.responsibility)+" ("+c.requirement_ids.map(escape).join(", ")+")")),"","Stack: "+(plan.architecture?.stack??[]).map(escape).join(", "),"","## Tasks",...plan.tasks.flatMap(t=>["- "+escape(t.id)+" — "+escape(t.title)+" ("+t.estimated_hours+" h; "+t.priority+")","  - Dependencies: "+t.depends_on.map(escape).join(", "),"  - Requirements: "+t.requirement_ids.map(escape).join(", "),...t.acceptance_criteria.map(c=>"  - Acceptance: "+escape(c))]),"","## Deferrals",...plan.deferred.map(d=>"- "+escape(d.requirement_id)+": "+escape(d.reason)),"","## Decisions",...plan.decisions.map(d=>"- "+escape(d)),"","## Assumptions",...plan.assumptions.map(a=>"- "+escape(a)),"","## Knowledge sources",...plan.sources.map(s=>"- "+escape(s.id)+" — "+escape(s.source)),"","Live review/risk fields are not stored in this snapshot."];
  return lines.join("\n")+"\n";
}
