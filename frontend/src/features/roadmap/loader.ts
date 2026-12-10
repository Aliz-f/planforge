import type {PlanForgeApi} from "../../api/client.ts";
import {ApiFailure} from "../../api/client.ts";
import type {RunDetails,ProjectDetails} from "../../api/generated.ts";
import type {RunIdentity} from "../../app/routeIdentity.mjs";
import {liveRoadmap,recordedRoadmap,savedRoadmap,type Roadmap} from "./model.ts";

export type RoadmapRead={plan:Roadmap|null;detail:RunDetails|null;current:ProjectDetails|null;notice:string|null};
export async function readRunRoadmap(api:PlanForgeApi,identity:RunIdentity,signal:AbortSignal):Promise<RoadmapRead>{
  const detail=await api.run(identity.runId,signal);
  if(detail.run.project_id!==identity.projectId)throw new ApiFailure(0,"identity_mismatch","This run does not belong to the requested project context.");
  let plan=liveRoadmap(detail),notice:string|null=null,current:ProjectDetails|null=null;
  if(!plan&&detail.run.state==="completed"&&!detail.live_pending&&!detail.operation_settlement_unknown){
    try{plan=recordedRoadmap(await api.recorded(identity.runId,signal),identity.projectId,identity.runId);}
    catch(error){if(!(error instanceof ApiFailure)||![404,409].includes(error.status))throw error;}
    if(!plan)notice="Complete recorded roadmap unavailable, omitted or not structurally usable.";
  }
  if(identity.projectId!==null){
    try{current=await api.project(identity.projectId,signal);}
    catch(error){if(!(error instanceof ApiFailure)||error.status!==404)throw error;}
  }
  return {plan,detail,current,notice};
}
export async function readSavedRoadmap(api:PlanForgeApi,id:string,revision:number,signal:AbortSignal):Promise<RoadmapRead>{
  const row=await api.revision(id,revision,signal);
  const current=await api.project(id,signal);
  return {plan:savedRoadmap(row),detail:null,current,notice:null};
}
