import {referenceIndex,referenceParts,referenceLabel,resolveReference} from "../src/features/roadmap/references.ts";
import {dependencyLayout} from "../src/features/roadmap/dependencyLayout.ts";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import {savedSchedule,savedRoadmap,liveRoadmap,recordedRoadmap,coverage,riskMatrix,compareRevisions,revisionNumber,taskCsv,csvCell,planJson,planMarkdown} from "../src/features/roadmap/model.ts";
import {WorkspaceCommands,canSave,saveSlotAvailable} from "../src/features/workspace/commands.ts";
import {ApiFailure} from "../src/api/client.ts";
const req={id:"R1",description:"Task system",priority:"must"};
const task=(id,estimated_hours,depends_on=[],extra={})=>({id,title:"Task "+id,estimated_hours,depends_on,priority:"must",requirement_ids:["R1"],acceptance_criteria:["Check "+id],...extra});
const architecture={pattern:"Modular monolith",rationale:"Simple",stack:["Python"],components:[{id:"C1",name:"API",responsibility:"Serve",requirement_ids:["R1"]}],alternatives:[],tradeoffs:[],source_ids:[]};
const tasks=[task("A",.1),task("B",.2,["A"]),task("C",.3),task("D",.4,["B","C"])];
const snapshot=(revision=1,extra={})=>({id:"p",name:"Project",revision,run_id:revision?"r":null,updated_at:"2026-01-01",capacity_hours:1,requirements:[req],tasks,architecture,assumptions:[],decisions:[],deferred_requirements:[],knowledge_sources:[],...extra});
const result={status:"complete",project_id:"p",base_revision:0,requirements:[req],tasks,architecture,assumptions:[],decisions:[],deferred_requirements:[],knowledge_sources:[],validation:{valid:true,total_hours:1,capacity_hours:1,errors:[]},planning_analysis:savedSchedule(tasks,1),risk_register:[],scope_optimization:null,critic_requested:true,critic_review:{verdict:"approve",summary:"Reviewed",findings:[]},clarification_questions:[],clarification_rounds:0,trace:[],reason:"Complete",next_action:"Implement",markdown:"# Plan"};
const run={run_id:"r",project_id:"p",state:"completed",summary:{result_artifact_id:"a"},settings_snapshot:{}};
const detail={run,result,control:{session_state:"completed"},save_available:true,workspace_idle:true,live_pending:false,operation_settlement_unknown:false,successor_run_id:null};
const artifact={run_id:"r",artifact_id:"a",kind:"plan_result",validation_status:"accepted",omissions:0,redactions:0,payload:result};
const target={runId:"r",projectId:"p"};
const info={idle:true,provider_ready:true,limits:{}};
const operation={operation:"save_project_plan",status:"committed",project_id:"p",revision:1,journal_run_id:"j",journal_status:"complete"};
test("saved schedule matches decimal CPM with tied critical paths, not float epsilon",()=>{
  const a=savedSchedule(tasks,1);
  assert.equal(a.total_effort_hours,1);assert.equal(a.remaining_capacity_hours,0);assert.equal(a.ideal_parallel_hours,.7);
  assert.deepEqual(a.critical_path,["A","B","D"]);assert.equal(a.critical_path_count,2);assert.deepEqual(a.critical_task_ids,["A","C","B","D"]);
  assert.deepEqual(a.parallel_start_groups,[{start_hours:0,task_ids:["A","C"]}]);
  assert.equal(a.task_schedule.find(t=>t.task_id==="D").earliest_start_hours,.3);
});
test("saved schedule invalid DAG, duplicate IDs, missing dependencies and over-capacity fail closed",()=>{
  for(const rows of [[],[task("A",1,["B"])],[task("A",1),task("A",1)],[task("A",1,["A"])],[task("A",-1)],[task("A",2)]])assert.equal(savedSchedule(rows,1),null);
  assert.equal(savedSchedule(tasks,null),null);assert.equal(savedSchedule(tasks,.9),null);
  const a=savedSchedule([task("A",2),task("B",1)],3);assert.equal(a.task_schedule.find(x=>x.task_id==="B").slack_hours,1);
});
test("exact live complete, recorded exact summary artifact and saved provenance remain separate",()=>{
  assert.equal(liveRoadmap(detail).source,"live");
  for(const d of [{...detail,live_pending:true},{...detail,result:{...result,status:"incomplete"}},{...detail,result:{...result,critic_review:null}},{...detail,run:{...run,project_id:"other"}}])assert.equal(liveRoadmap(d),null);
  const recorded={provenance:"recorded",run,artifact};
  assert.equal(recordedRoadmap(recorded,"p","r").source,"recorded");
  for(const v of [{...recorded,artifact:{...artifact,artifact_id:"wrong"}},{...recorded,artifact:{...artifact,omissions:1}},{...recorded,artifact:{...artifact,payload:{omitted:"metadata_only"}}},{...recorded,run:{...run,state:"incomplete"}}])assert.equal(recordedRoadmap(v,"p","r"),null);
  assert.equal(recordedRoadmap(recorded,"other","r"),null);
  const saved=savedRoadmap(snapshot());assert.equal(saved.source,"saved");assert.equal(saved.result,null);assert.equal(saved.revision,1);
  assert.equal(savedRoadmap(snapshot(0,{tasks:[],capacity_hours:null})).analysis,null);
});
test("coverage uses only exact mapped tasks/components/deferrals, never implemented status",()=>{
  const plan=savedRoadmap(snapshot(1,{requirements:[req,{id:"R2",description:"Optional",priority:"could"},{id:"R3",description:"Missing",priority:"should"}],deferred_requirements:[{requirement_id:"R2",reason:"Deferred"}]}));
  const rows=coverage(plan);assert.deepEqual(rows.map(x=>x.status),["Scheduled","Deferred","Unmapped"]);assert.equal(rows[0].tasks.length,4);assert.deepEqual(rows[0].components.map(c=>c.id),["C1"]);
});
test("exact revision comparison stable-ID field changes and immutable identities",()=>{
  const before=snapshot(1),after=snapshot(2,{tasks:[...tasks.slice(1),task("E",.1)],requirements:[{...req,description:"Changed"}]});
  const changes=compareRevisions(before,after);
  assert.ok(changes.some(x=>x.field==="tasks"&&x.id==="A"&&x.kind==="removed"));assert.ok(changes.some(x=>x.field==="tasks"&&x.id==="E"&&x.kind==="added"));assert.ok(changes.some(x=>x.field==="requirements"&&x.id==="R1"&&x.kind==="changed"));assert.equal(before.tasks.length,4);
  assert.throws(()=>compareRevisions(after,before));assert.throws(()=>compareRevisions(before,{...after,id:"other"}));
  for(const raw of ["","01","-1","1.5","9007199254740992",null])assert.equal(revisionNumber(raw),null);
  assert.equal(revisionNumber("0"),0);
});
test("plan exports preserve source and CSV protects leading spreadsheet formula characters",()=>{
  for(const val of ["=1+1"," +SUM(A1)","-1","@cmd"," \t=1","\ttext"])assert.ok(csvCell(val).startsWith("\"'"));
  assert.equal(csvCell('a,"b"'),'"a,""b"""');
  const p=savedRoadmap(snapshot(1,{tasks:[task("A",1,[],{title:"=1+1"})]}));
  assert.ok(taskCsv(p).includes("\"'=1+1\""));const json=JSON.parse(planJson(p));assert.equal(json.provenance,"saved");assert.deepEqual(json.plan,p.snapshot);
  assert.ok(planMarkdown(p).includes("Immutable saved revision 1"));assert.ok(planMarkdown(liveRoadmap(detail)).includes("live accepted result"));
});
test("save requires exact live receipt/current revision and real consent, rejects stale before write",async()=>{
  assert.equal(canSave(detail,snapshot(0)),true);assert.equal(canSave(detail,snapshot(1)),false);assert.equal(canSave({...detail,save_available:false},snapshot(0)),false);
  let writes=0,current=snapshot(1);
  const api={workspace:async()=>info,run:async()=>detail,project:async()=>current,save:async()=>{writes++;return operation;}};
  const c=new WorkspaceCommands(api);
  await c.save(target,0,false);await c.save(target,0,true);assert.equal(writes,0);assert.equal(c.snapshot().phase,"rejected");
  c.dismiss();current=snapshot(0);
  await Promise.all([c.save(target,0,true),c.save(target,0,true)]);assert.equal(writes,1);assert.equal(c.snapshot().phase,"operation");
  await c.save(target,0,true);assert.equal(writes,1);
});
test("matching admission notice permits only explicit exact save after fresh eligibility checks",async()=>{
  for(const scenario of ["valid","busy","pending-run","stale","missing-receipt","wrong-identity","unapproved-critic"]){
    let writes=0,reads=0;
    const observed=scenario==="pending-run"?{...detail,live_pending:true}:scenario==="missing-receipt"?{...detail,save_available:false}:scenario==="wrong-identity"?{...detail,run:{...run,run_id:"other"}}:scenario==="unapproved-critic"?{...detail,result:{...result,critic_review:{...result.critic_review,verdict:"revise"}}}:detail;
    const api={start:async()=>({accepted:true,run_id:"r"}),workspace:async()=>({...info,idle:scenario!=="busy"||reads===0}),run:async()=>observed,project:async()=>snapshot(scenario==="stale"?1:0),save:async(id,body)=>{writes++;assert.equal(id,"r");assert.deepEqual(body,{approved:true});return operation;}};
    const coordinator=new WorkspaceCommands(api,()=>"a".repeat(32));
    await coordinator.start({request:"Plan",capacity_hours:1,project_id:"p",capture_mode:"detailed",critic_enabled:true,interactive:false});
    reads++;
    assert.equal(coordinator.snapshot().phase,"accepted");
    assert.equal(saveSlotAvailable(coordinator.snapshot(),target),true);
    for(const other of [{runId:"other",projectId:"p"},{runId:"r",projectId:"other"},{runId:"r",projectId:null}]){
      assert.equal(saveSlotAvailable(coordinator.snapshot(),other),false);
      await coordinator.save(other,0,true);
    }
    await coordinator.save(target,0,false);assert.equal(writes,0);assert.equal(coordinator.snapshot().phase,"accepted");
    const first=coordinator.save(target,0,true);
    assert.equal(coordinator.snapshot().phase,"pending");assert.equal(saveSlotAvailable(coordinator.snapshot(),target),false);
    await Promise.all([first,coordinator.save(target,0,true)]);
    assert.equal(writes,scenario==="valid"?1:0,scenario);
    assert.equal(coordinator.snapshot().phase,scenario==="valid"?"operation":"rejected",scenario);
    assert.equal(saveSlotAvailable(coordinator.snapshot(),target),false);
  }
  assert.equal(saveSlotAvailable({phase:"unknown"},target),false);
});
test("unknown save never replays; exact next revision and linked journal are observed",async()=>{
  let writes=0;const api={workspace:async()=>info,run:async(id)=>id==="j"?{...detail,run:{...run,run_id:"j"}}:detail,project:async()=>snapshot(0),runs:async()=>[],revision:async(id,n)=>{assert.equal(id,"p");assert.equal(n,1);return snapshot(1);},save:async(id,body)=>{assert.equal(id,"r");assert.deepEqual(body,{approved:true});writes++;return {...operation,status:"unknown",revision:null};}};
  const c=new WorkspaceCommands(api);await c.save(target,0,true);assert.equal(c.snapshot().phase,"unknown");
  await c.save(target,0,true);await c.retrySameStart();assert.equal(writes,1);
  await c.reconcile();assert.equal(c.snapshot().reconciliation.revision.run_id,"r");assert.equal(c.snapshot().reconciliation.journal.run.run_id,"j");
  await c.retrySameStart();assert.equal(writes,1);
});
test("lost save response remains unknown, no automatic retry, next snapshot may be absent",async()=>{
  let writes=0;const api={workspace:async()=>info,run:async()=>detail,project:async()=>snapshot(0),runs:async()=>[],revision:async()=>{throw new ApiFailure(404,"not_found","missing");},save:async()=>{writes++;throw new ApiFailure(503,"unknown","unknown",true);}};
  const c=new WorkspaceCommands(api);await c.save(target,0,true);assert.equal(c.snapshot().phase,"unknown");await c.reconcile();assert.equal(c.snapshot().reconciliation.revision,null);await c.retrySameStart();assert.equal(writes,1);
});

test("risk matrix counts only recorded likelihood and impact, including empty cells",()=>{
  const rows=riskMatrix([{likelihood:"medium",impact:"high"},{likelihood:"medium",impact:"high"},{likelihood:"low",impact:"medium"}]);
  assert.deepEqual(rows.map(x=>[x.likelihood,x.counts.map(c=>c.count)]),[["high",[0,0,0]],["medium",[0,0,2]],["low",[0,1,0]]]);
  assert.equal(riskMatrix([]).flatMap(r=>r.counts).reduce((a,c)=>a+c.count,0),0);
});

test("roadmap presentation does not import diagnostic raw payload or render preformatted JSON",()=>{
  for(const name of ["Views.tsx","RoadmapWorkspace.tsx","SaveExport.tsx"]){
    const c=readFileSync(new URL("../src/features/roadmap/"+name,import.meta.url),"utf8");
    assert.doesNotMatch(c,/<Payload\b|<pre\b/,name);
  }
});

test("dependency layout layers recorded prerequisites, preserves exact edges and handles cycles",()=>{
 const rows=[{id:"T1",depends_on:[]},{id:"T2",depends_on:["T1"]},{id:"T4",depends_on:["T1"]},{id:"T3",depends_on:["T2","T4"]},{id:"T5",depends_on:["T3","T4"]},{id:"T6",depends_on:["T5"]},{id:"T8",depends_on:["T1"]}];
 const l=dependencyLayout(rows,rows);assert.equal(l.edges.length,8);for(const e of l.edges)assert.ok(l.positions.get(e.from).x<l.positions.get(e.to).x);assert.equal(l.positions.get("T2").layer,l.positions.get("T4").layer);assert.equal(l.positions.get("T6").layer,4);assert.deepEqual(l.unresolved,[]);
 const subset=dependencyLayout(rows,[rows[0],rows[5]]);assert.equal(subset.edges.length,0);assert.equal(subset.positions.get("T6").layer,4);
 const cycle=[{id:"A",depends_on:["B"]},{id:"B",depends_on:["A"]}];assert.deepEqual(dependencyLayout(cycle,cycle).unresolved,["A","B"]);
});

test("architecture references use exact IDs, first appearance order and immutable originals",()=>{
 const s1={id:"fastapi-abc-s0003",source:"testing.md",score:.4,text:"Test"},s2={id:"fastapi-def-s0002",source:"docker.md",score:.3,text:"Deploy"};
 const rationale="Test (R1), deploy [fastapi-def-s0002], then [fastapi-abc-s0003]. Repeat [fastapi-def-s0002]. (ordinary words) (30 hours)";
 const plan={requirements:[req],sources:[s1,s2],architecture:{...architecture,rationale,source_ids:[s1.id,s2.id]},decisions:[],assumptions:[]};const original=JSON.stringify(plan);
 const index=referenceIndex(plan);assert.equal(index.byId.get(s2.id).number,1);assert.equal(index.byId.get(s1.id).number,2);
 const parts=referenceParts(rationale,index);assert.deepEqual(parts.filter(p=>p.reference).map(p=>p.text),["[R1]","[1]","[2]","[1]"]);assert.ok(parts.map(p=>p.text).join("").includes("(ordinary words) (30 hours)"));assert.equal(JSON.stringify(plan),original);
 assert.deepEqual(referenceParts("(R1, R9)",index).filter(p=>p.reference).map(p=>[p.text,p.reference.resolved]),[["[R1]",true],["[R9?]",false]]);
 assert.equal(resolveReference(index,"fastapi-absent-s0009").resolved,false);assert.equal(referenceLabel(resolveReference(index,"fastapi-absent-s0009")),"[?]");
 const duplicate=referenceIndex({...plan,sources:[s1,s1,s2]});assert.equal(duplicate.byId.get(s1.id).resolved,false);assert.equal(duplicate.byId.get(s1.id).number,undefined);
 const absent=referenceIndex({...plan,sources:[s2]});assert.equal(absent.byId.get(s1.id).resolved,false);assert.equal(absent.byId.get(s1.id).declared,true);
 assert.equal(referenceParts("[ordinary label] (30 hours)",index).map(p=>p.text).join(""),"[ordinary label] (30 hours)");
});
