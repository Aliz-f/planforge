import type {PlanForgeApi} from "../../api/client.ts";
import {ApiFailure} from "../../api/client.ts";
import type {RunDetails,RunSummary} from "../../api/generated.ts";
import {mapping,observedNumber,terminalStates} from "../execution/evidence.ts";
import {recordedRoadmap,comparePlanFields,type Roadmap,type Change} from "../roadmap/model.ts";
import {validIdentity} from "../../app/routeIdentity.mjs";
export type HistoryFilters={state:string;capture:string;day:string};
export const emptyFilters:HistoryFilters={state:"",capture:"",day:""};
export function filterHistory(rows:RunSummary[],filters:HistoryFilters){
  return rows.filter(r=>(!filters.state||r.state===filters.state)&&(!filters.capture||r.capture_mode===filters.capture)&&(!filters.day||r.created_at.startsWith(filters.day)));
}
export function comparableRun(detail:RunDetails){
  return terminalStates.has(detail.run.state)&&detail.run.ended_at!==null&&!detail.live_pending&&!detail.operation_settlement_unknown;
}
export function recordedMetrics(detail:RunDetails){
  const summary=mapping(detail.run.summary),metrics=mapping(mapping(summary.metadata??summary).metrics),tokens=mapping(metrics.token_usage);
  return {wall_duration_ms:observedNumber(metrics.wall_duration_ms)??observedNumber(detail.elapsed_ms),model_turns:observedNumber(metrics.model_turns),tool_requests:observedNumber(metrics.tool_requests),tool_error:observedNumber(metrics.tool_error),transport_attempts:observedNumber(metrics.transport_attempts),transport_retries:observedNumber(metrics.transport_retries),total_token_count:observedNumber(tokens.total_token_count)};
}
export type ComparedRun={detail:RunDetails;plan:Roadmap|null};
export async function readComparedRun(api:PlanForgeApi,id:string,signal:AbortSignal):Promise<ComparedRun>{
  if(!validIdentity(id))throw new ApiFailure(0,"invalid_request","Select a valid exact run identifier.");
  const detail=await api.run(id,signal);
  if(detail.run.run_id!==id||!comparableRun(detail))throw new ApiFailure(0,"not_comparable","Select a settled terminal run. Active or unsettled records cannot be compared.");
  let plan:Roadmap|null=null;
  if(detail.run.state==="completed"&&detail.run.settings_snapshot.operation==null){
    try{plan=recordedRoadmap(await api.recorded(id,signal),detail.run.project_id,id);}
    catch(error){if(!(error instanceof ApiFailure)||![404,409].includes(error.status))throw error;}
  }
  return {detail,plan};
}
export function compareRecordedPlans(before:Roadmap,after:Roadmap):Change[]{
  if(before.source!=="recorded"||after.source!=="recorded"||!before.runId||!after.runId||before.runId===after.runId)throw Error("Different recorded plans required");
  const fields=(p:Roadmap)=>({requirements:p.requirements,tasks:p.tasks,knowledge_sources:p.sources,deferred_requirements:p.deferred,capacity_hours:p.capacity,architecture:p.architecture,assumptions:p.assumptions,decisions:p.decisions});
  return comparePlanFields(fields(before),fields(after));
}
