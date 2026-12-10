import type { ProjectDetails, ProjectSummary, RunSummary } from "./generated.ts";
import type { WorkspaceInfo } from "./client.ts";
export function runRow(row:RunSummary) {
  return {runId:row.run_id,projectId:row.project_id,parentRunId:row.parent_run_id,createdAt:row.created_at,state:row.state,outcome:row.outcome,operation:row.operation,elapsedMs:row.elapsed_ms,captureMode:row.capture_mode};
}
export function projectRow(row:ProjectSummary) {
  return {projectId:row.id,name:row.name,revision:row.revision,updatedAt:row.updated_at,runId:row.run_id};
}
export function projectStats(row:ProjectDetails) {
  return {requirementCount:row.requirements.length,taskCount:row.tasks.length,estimatedHours:row.tasks.reduce((n,t)=>n+t.estimated_hours,0),capacityHours:row.capacity_hours};
}
export function workspaceFlags(info:WorkspaceInfo) {
  return {idle:info.idle,credentialConfigured:info.credential_configured,providerConfigured:info.provider_ready,limits:info.limits};
}
