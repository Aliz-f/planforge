import { test } from "node:test";
import assert from "node:assert/strict";
import {WorkspaceCommands,planningBody,createBody,blocked} from "../src/features/workspace/commands.ts";
import {nextCursor} from "../src/features/workspace/data.ts";
import {routeIdentity,runPath,planningContext,projectPath,selectedProject} from "../src/app/routeIdentity.mjs";
import {ApiFailure} from "../src/api/client.ts";

const limits={max_input_chars:40,capture_mode:"metadata"};
const info={provider_ready:true,idle:true,limits};
const draft={request:"Build service",capacity_hours:1,project_id:null,capture_mode:"metadata",critic_enabled:false,interactive:false};
const id="a".repeat(32);
const created={operation:"create_project",status:"committed",project_id:"new",revision:0,journal_run_id:"journal",journal_status:"ok"};
test("exact standalone, saved revision and explicit planning context routes",()=>{
  assert.deepEqual(routeIdentity("/runs/abc/execution/live"),{projectId:null,runId:"abc"});
  assert.equal(runPath({projectId:null,runId:"abc"},"roadmap"),"/runs/abc/roadmap");
  assert.equal(runPath({projectId:"bad/id",runId:"abc"},"roadmap"),null);
  assert.equal(projectPath("p",0),"/projects/p/revisions/0/roadmap");
  assert.equal(projectPath("p",2**53),null);
  assert.deepEqual(planningContext("?context=project&project=p"),{valid:true,projectId:"p"});
  assert.deepEqual(planningContext("?context=standalone"),{valid:true,projectId:null});
  for(const query of ["?context=project","?project=p","?context=standalone&project=p","?context=project&project=p&project=q","?context=other"])assert.equal(planningContext(query).valid,false);
  assert.equal(selectedProject("/planning/new","?context=project&project=p"),"p");
  assert.equal(selectedProject("/runs/a/execution","?project=p"),null);
});
test("planning defaults and exact payload obey server limits, metadata and continuation",()=>{
  const input={request:"  Build  ",hours:".5",critic:false,interactive:true,capture:"metadata",projectId:"p"};
  assert.deepEqual(planningBody(input,limits),{request:"  Build  ",capacity_hours:.5,critic_enabled:false,interactive:false,capture_mode:"metadata",project_id:"p"});
  assert.equal(planningBody({...input,projectId:null},limits).interactive,true);
  for(const next of [{request:" "},{request:"x".repeat(41)},{hours:""},{hours:"NaN"},{hours:"Infinity"},{hours:"0"},{hours:"-1"},{capture:"detailed"},{projectId:"bad/id"}])assert.equal(planningBody({...input,...next},limits),null);
  assert.equal(createBody("new","Good name","metadata",limits).project_id,"new");
  for(const name of [" ","bad\nname","x".repeat(201)])assert.equal(createBody("new",name,"metadata",limits),null);
});
test("bounded keyset cursor uses last exact row only; no fabricated total",()=>{
  assert.equal(nextCursor([{id:"a"},{id:"b"}],2,row=>row.id),"b");
  assert.equal(nextCursor([{id:"a"}],2,row=>row.id),null);
  assert.equal(nextCursor([{id:"a"},{id:"a"}],2,row=>row.id),null);
});
test("same tick duplicate start blocked and accepted ID stays until explicit dismissal",async()=>{
  const calls=[];
  const api={workspace:async()=>info,start:async body=>{calls.push(body);return {accepted:true,run_id:"run_a"};}};
  const coordinator=new WorkspaceCommands(api,()=>id);
  const a=coordinator.start(draft),b=coordinator.start(draft);
  assert.equal(coordinator.snapshot().phase,"pending");assert.equal(blocked(coordinator.snapshot()),true);
  await Promise.all([a,b]);assert.equal(calls.length,1);assert.equal(calls[0].submission_id,id);
  await coordinator.start(draft);assert.equal(calls.length,1);
  assert.deepEqual(coordinator.snapshot(),{phase:"accepted",run:{accepted:true,run_id:"run_a"},projectId:null});
});
test("lost start response survives navigation; read-only reconcile before explicit same ID",async()=>{
  const calls=[];let attempts=0;
  const api={workspace:async()=>info,runs:async()=>[],start:async body=>{calls.push(body);if(!attempts++)throw new ApiFailure(503,"outcome_unknown","unknown",true);return {accepted:true,run_id:"r"};}};
  const coordinator=new WorkspaceCommands(api,()=>id);
  await coordinator.start(draft);
  assert.equal(coordinator.snapshot().phase,"unknown");
  await coordinator.retrySameStart();await coordinator.start({...draft,request:"Changed"});
  assert.equal(calls.length,1);
  await coordinator.reconcile();assert.equal(calls.length,1);assert.equal(coordinator.snapshot().reconciliation.observed,true);
  await coordinator.retrySameStart();assert.equal(calls.length,2);assert.deepEqual(calls[0],calls[1]);assert.equal(coordinator.snapshot().phase,"accepted");
});
test("unknown creation cannot replay; exact read before explicit release",async()=>{
  let calls=0;
  const api={workspace:async()=>info,runs:async()=>[],run:async journalId=>{assert.equal(journalId,"journal");return {run:{run_id:journalId,project_id:"new",state:"failed",outcome:"error"}};},project:async()=>{throw new ApiFailure(404,"not_found","missing");},createProject:async()=>{calls++;return {...created,status:"unknown"};}};
  const coordinator=new WorkspaceCommands(api,()=>id);
  const body={project_id:"new",name:"New",capture_mode:"metadata"};
  await coordinator.create(body);assert.equal(coordinator.snapshot().phase,"unknown");
  coordinator.acknowledgeUnknown();await coordinator.create(body);await coordinator.retrySameStart();assert.equal(calls,1);
  await coordinator.reconcile();assert.equal(coordinator.snapshot().reconciliation.project,null);assert.equal(coordinator.snapshot().operation.journal_run_id,"journal");assert.equal(coordinator.snapshot().reconciliation.journal.run.state,"failed");
  await coordinator.create(body);assert.equal(calls,1);coordinator.acknowledgeUnknown();assert.equal(coordinator.snapshot().phase,"idle");
});
test("committed create preserves actual operation and prevents duplicate submission",async()=>{
  let calls=0;
  const api={workspace:async()=>info,createProject:async()=>{calls++;return created;}};
  const coordinator=new WorkspaceCommands(api,()=>id);
  const body={project_id:"new",name:"New",capture_mode:"metadata"};
  await Promise.all([coordinator.create(body),coordinator.create(body)]);
  await coordinator.create(body);assert.equal(calls,1);assert.deepEqual(coordinator.snapshot(),{phase:"operation",operation:created});
});
test("pre-admission rejection does not become false unknown and no command on unavailable provider",async()=>{
  let writes=0;const api={workspace:async()=>({...info,provider_ready:false}),start:async()=>{writes++;}};
  const coordinator=new WorkspaceCommands(api,()=>id);
  await coordinator.start(draft);assert.equal(coordinator.snapshot().phase,"rejected");assert.equal(writes,0);
});
