import {activityBoundaries,messageBoundaries,messageEvidenceEvents,modelContext,roleLabel,contentDescription} from "../src/features/execution/messageModel.ts";
import {test} from "node:test";
import assert from "node:assert/strict";
import {observedSpans,observedIntervals,toolEvidence,observedMetrics,comparableArtifacts,compareArtifacts,resultArtifact,reviewTarget,messageEvents,messageObservations,knowledgeEvidence,mcpDiscovery,metadata,durationLabel,messageExcerpt,plainMessageText,budgetProgress} from "../src/features/execution/evidence.ts";
const run={run_id:"r",project_id:null,state:"running",summary:null};
const e=(seq,kind,span_id=null,parent_span_id=null,payload={},status="info")=>({seq,kind,span_id,parent_span_id,payload,status,run_id:"r",actor:"ProjectPlanner",redactions:0,omissions:0});
const a=(seq,kind,payload,extra={})=>({seq,kind,payload,artifact_id:"artifact_"+seq,run_id:"r",omissions:0,redactions:0,validation_status:"draft",...extra});
test("observed graph uses exact parent and matching end only, no guessed child or missing end",()=>{
  const events=[e(1,"agent_start","agent",null),e(2,"tool_requested","tool","agent",{tool_name:"consult_architect"}),e(3,"agent_start","child","tool"),e(4,"tool_end","other","agent",{},"ok"),e(5,"tool_end","tool","agent",{duration_ms:4,dispatched:true},"error")];
  const spans=observedSpans(events,true);
  assert.deepEqual(spans.map(s=>[s.id,s.parent,s.endSeq,s.status]),[["agent",null,null,"End unavailable"],["tool","agent",5,"error"],["child","tool",null,"End unavailable"]]);
  assert.equal(spans[1].durationMs,4);assert.equal(spans[1].dispatched,true);
  assert.equal(observedSpans(events,false)[2].status,"Open");
});
test("tool requested/admitted/native return/application envelope remain separate",()=>{
  const events=[e(1,"tool_requested","a",null,{tool_name:"retrieve"}),e(2,"tool_start","a"),e(3,"tool_result","a",null,{result:[{id:"chunk"}]}),e(4,"tool_end","a",null,{dispatched:true},"error"),e(5,"tool_blocked","b",null,{tool_name:"other",dispatched:false},"blocked"),e(6,"tool_result",null)];
  const groups=toolEvidence(events);assert.equal(groups.length,3);assert.equal(groups[0].name,"retrieve");assert.equal(groups[0].requested.seq,1);assert.equal(groups[0].admitted.seq,2);assert.equal(groups[0].returned[0].seq,3);assert.equal(groups[0].end.status,"error");assert.equal(groups[1].requested,undefined);assert.equal(groups[1].dispatched,false);assert.equal(groups[2].id,"event:6");
});
test("metadata-only payload does not recover omitted messages",()=>{
  const event=e(1,"model_request","m",null,{omitted:"metadata_only",metadata:{stream:false}});
  assert.deepEqual(messageEvents([event,e(2,"tool_result","t")]),[event]);
  assert.deepEqual(metadata(event.payload),{stream:false});
  assert.equal(metadata(event.payload).messages,undefined);
});
test("recorded summary takes precedence; partial token counts remain unknown",()=>{
  const events=[e(1,"model_request","m"),e(2,"model_response","m",null,{usage:{input_token_count:10,output_token_count:null,total_token_count:15}}),e(3,"model_request","n")];
  const partial=observedMetrics(run,events,true);assert.equal(partial.metrics.token_usage.input_token_count,null);assert.equal(partial.metrics.usage_observed_subtotal.input_token_count,10);assert.equal(partial.metrics.usage_coverage.input_token_count.total_turns,2);assert.equal(partial.metrics.token_usage.output_token_count,null);
  assert.equal(observedMetrics(run,events.slice(0,2),false).metrics.token_usage.input_token_count,10);
  assert.equal(observedMetrics(run,events.slice(0,2),true).metrics.token_usage.input_token_count,null);
  assert.equal(observedMetrics({...run,summary:{metadata:{metrics:{model_turns:7,token_usage:{total_token_count:null}}},omitted:"metadata_only"}},events,true).metrics.model_turns,7);
});
test("only exact visible same-kind ordered artifacts can be compared",()=>{
  const before=a(2,"candidate",{candidate:{tasks:[1]},stage:"first"}),after=a(3,"candidate",{stage:"first",candidate:{tasks:[2]}});
  assert.deepEqual(compareArtifacts(before,after).changes.map(c=>c.key),["candidate"]);
  assert.equal(compareArtifacts(before,a(4,"candidate",{stage:"first",candidate:{tasks:[1]}})).changes.length,0);
  for(const other of [a(4,"review",{}),a(4,"candidate",{omitted:"metadata_only"},{omissions:1}),a(4,"candidate",{}, {run_id:"other"}),a(1,"candidate",{})])assert.throws(()=>compareArtifacts(before,other));
  assert.equal(comparableArtifacts([a(1,"candidate",null),a(2,"candidate",{omitted:"metadata_only"}),before]).length,1);
});
test("exact review and result references; no approval by artifact chronology",()=>{
  const candidate=a(2,"candidate",{}),later=a(4,"candidate",{}),review=a(3,"review",{reviewed_candidate_ref:"artifact_2"}),result=a(5,"plan_result",{});
  assert.equal(reviewTarget(review,[candidate,later])?.artifact_id,candidate.artifact_id);
  assert.equal(reviewTarget({...review,payload:{reviewed_candidate_ref:"artifact_4"}},[candidate,later]),null);
  assert.equal(reviewTarget({...review,omissions:1},[candidate]),null);
  assert.equal(resultArtifact({...run,summary:{result_artifact_id:"artifact_5"}},[candidate,result]),result);
  assert.equal(resultArtifact({...run,summary:{}},[result]),null);
});

import {WorkspaceCommands,answerBody,canCancel,canRetry,clarificationQuestions} from "../src/features/workspace/commands.ts";
import {ApiFailure} from "../src/api/client.ts";
const target={runId:"parent",projectId:null};
const detail=(state="incomplete",extra={})=>({run:{run_id:"parent",project_id:null,state,settings_snapshot:{}},control:{session_state:state},live_pending:false,operation_settlement_unknown:false,successor_run_id:null,result:null,...extra});
const waiting=detail("incomplete",{control:{session_state:"waiting_for_input"},result:{clarification_questions:["Which database?"]}});
const info={provider_ready:true,idle:true,limits:{max_clarification_answer_chars:1000}};
const draft={request:"Fresh request",capacity_hours:10,project_id:null,critic_enabled:false,interactive:false,capture_mode:"metadata"};
const sid="f".repeat(32);
test("exact live controls reject stale successor, memory operation and waiting retry",()=>{
  assert.equal(canCancel(waiting),true);assert.equal(canRetry(waiting),false);assert.deepEqual(clarificationQuestions(waiting),["Which database?"]);
  assert.equal(canCancel(detail("running",{live_pending:true})),true);assert.equal(canCancel(detail("completed")),false);
  assert.equal(canRetry(detail()),true);assert.equal(canRetry(detail("completed")),false);
  for(const d of [{...waiting,successor_run_id:"new"},{...waiting,run:{...waiting.run,settings_snapshot:{operation:"create_project"}}}]){
    assert.equal(canCancel(d),false);assert.equal(canRetry(d),false);assert.deepEqual(clarificationQuestions(d),[]);
  }
  assert.equal(answerBody(["SQLite"],["Which database?"]),true);assert.equal(answerBody([""],["Which database?"]),false);
  assert.equal(answerBody(["bad\nanswer"],["Which database?"]),false);assert.equal(answerBody(["x".repeat(1001)],["Which database?"]),false);
});
test("answer is exact, duplicate blocked, stale question rejected before command",async()=>{
  const calls=[];const api={workspace:async()=>info,run:async()=>waiting,answer:async(id,body)=>{calls.push([id,body]);return {run_id:"child",accepted:true};}};
  const c=new WorkspaceCommands(api,()=>sid);
  await c.answer(target,["Other?"],["SQLite"]);assert.equal(c.snapshot().phase,"rejected");assert.equal(calls.length,0);
  await Promise.all([c.answer(target,["Which database?"],["SQLite"]),c.answer(target,["Which database?"],["SQLite"])]);
  assert.deepEqual(calls,[["parent",{answers:["SQLite"],submission_id:sid}]]);assert.equal(c.snapshot().run.run_id,"child");
});
test("linked retry requires explicit input and same project, uncertain replay retains exact ID",async()=>{
  const calls=[];let attempt=0;
  const api={workspace:async()=>info,run:async()=>detail(),runs:async()=>[],retry:async(id,body)=>{calls.push([id,body]);if(!attempt++)throw new ApiFailure(503,"unknown","unknown",true);return {accepted:true,run_id:"child"};}};
  const c=new WorkspaceCommands(api,()=>sid);
  await c.retry(target,{...draft,project_id:"different"});assert.equal(calls.length,0);
  await c.retry(target,draft);assert.equal(c.snapshot().phase,"unknown");await c.retrySameStart();assert.equal(calls.length,1);
  await c.reconcile();assert.equal(c.snapshot().reconciliation.target.run.run_id,"parent");await c.retrySameStart();
  assert.equal(calls.length,2);assert.deepEqual(calls[0],calls[1]);assert.equal(c.snapshot().phase,"accepted");
});
test("cancel exact, explicit true, lost response never replayed",async()=>{
  const calls=[];let current=detail("running",{live_pending:true});
  const api={workspace:async()=>info,run:async()=>current,runs:async()=>[],cancel:async(id,body)=>{calls.push([id,body]);throw new ApiFailure(503,"unknown","unknown",true);}};
  const c=new WorkspaceCommands(api,()=>sid);
  await Promise.all([c.cancel(target),c.cancel(target)]);assert.deepEqual(calls,[["parent",{approved:true}]]);assert.equal(c.snapshot().phase,"unknown");
  current=detail("cancelled");await c.reconcile();await c.retrySameStart();assert.equal(calls.length,1);assert.equal(c.snapshot().reconciliation.target.run.state,"cancelled");
  c.acknowledgeUnknown();await c.cancel(target);assert.equal(calls.length,1);assert.equal(c.snapshot().phase,"rejected");
});

test("message projection preserves captured role, duplicate observations and omitted fields",()=>{
  const first=e(1,"model_request","m",null,{messages:[{role:"user",contents:[{type:"text",text:"A"}]}],system_instructions:[{role:"system",contents:[{type:"text",text:"B"}]}]});
  const rows=messageObservations([first,e(2,"model_response","m",null,{omitted:"metadata_only"})]);
  assert.deepEqual(rows.map(r=>[r.event.seq,r.role]),[[1,"user"],[1,"system"],[2,null]]);
  assert.equal(rows[2].content.omitted,"metadata_only");assert.equal(rows[0].content[0].text,"A");
});
test("knowledge evidence is exact native return, not guessed from unrelated tool; MCP discovery explicit",()=>{
  const chunk={id:"c",source:"s",score:.8,text:"excerpt"};
  const events=[e(1,"tool_requested","t",null,{tool_name:"search_knowledge",arguments:{query:"q"}}),e(2,"tool_result","t",null,{result:JSON.stringify({ok:true,chunks:[chunk],error_code:null})}),e(3,"tool_end","t",null,{result:{ok:true,chunks:[{...chunk,id:"fake"}]}}),e(4,"feedback",null,null,{stage:"mcp_discovery",protocol:"mcp_stdio"})];
  assert.deepEqual(knowledgeEvidence(events),[{key:"2:0",seq:2,spanId:"t",id:"c",source:"s",text:"excerpt",score:.8,query:"q"}]);
  assert.deepEqual(mcpDiscovery(events),[events[3]]);
});

test("elapsed intervals use exact recorded endpoints and never extend unmatched spans",()=>{
  const events=[{...e(1,"agent_start","a"),elapsed_ms:5},{...e(2,"tool_requested","b","a"),elapsed_ms:6},{...e(3,"tool_end","b","a",{},"ok"),elapsed_ms:9},{...e(4,"agent_start","c"),elapsed_ms:12},{...e(5,"agent_end","c",null,{},"ok"),elapsed_ms:3}];
  const spans=observedSpans(events,true);
  assert.deepEqual(observedIntervals(events,spans).map(x=>[x.span.id,x.startMs,x.endMs]),[["a",5,null],["b",6,9],["c",12,null]]);
  assert.equal(observedIntervals([{...events[0],elapsed_ms:null}],spans).length,0);
});

test("readable evidence never invents text, elapsed values or budget limits",()=>{
  assert.equal(durationLabel(41733),"41.73 s");assert.equal(durationLabel(10),"10 ms");assert.equal(durationLabel(null),"Unavailable");
  assert.equal(messageExcerpt([{type:"text",text:"A\nB"},{type:"tool_call",name:"search"}]),"A\nB");
  assert.equal(plainMessageText([{type:"text",text:"A\nB"},{type:"text",text:"C"}]),"A\nB\nC");
  assert.equal(plainMessageText([{type:"text",text:"A"},{type:"tool_call"}]),null);
  assert.equal(plainMessageText('{"text":"literal"}'),'{"text":"literal"}');
  assert.deepEqual(budgetProgress(5,16),{used:5,limit:16,percent:31.25});
  assert.equal(budgetProgress(null,16),null);assert.equal(budgetProgress(3,0),null);
});

test("model boundaries use exact span, actor, parent, run and ordered unique endpoints",()=>{
 const rows=[e(1,"agent_start","a"),e(2,"model_request","m","a"),e(3,"model_response","m","other"),e(4,"model_response","m","a",{},"ok"),e(5,"model_request","n","a"),e(6,"model_error","n","a",{},"error"),e(7,"model_request","x","a"),e(8,"model_request","x","a"),e(9,"model_response","x","a")];
 const turns=messageBoundaries(rows,"model");assert.deepEqual(turns.map(t=>[t.start?.seq,t.end?.seq]),[[2,4],[undefined,3],[5,6],[7,undefined],[8,undefined],[undefined,9]]);assert.equal(activityBoundaries(rows).length,1);assert.equal(messageEvidenceEvents(rows).length,9);
 assert.equal(messageBoundaries([e(1,"model_request","m","a"),{...e(2,"model_response","m","a"),run_id:"other"}],"model").length,2);
});
test("only complete exact previous request prefixes within the same invocation are collapsed",()=>{
 const user={role:"user",contents:[{type:"text",text:"Input"}]},tool={role:"tool",contents:[{type:"function_result",call_id:"c",result:{ok:true}}]};
 const rows=[e(1,"model_request","m","a",{messages:[user]}),e(2,"model_response","m","a",{messages:[]}),e(3,"model_request","n","a",{messages:[user,tool]}),e(4,"model_response","n","a"),e(5,"model_request","z","b",{messages:[user,tool]})];
 const turns=messageBoundaries(rows,"model");const context=modelContext(turns,turns[1]);assert.equal(context.repeated.length,1);assert.equal(context.previousSeq,1);assert.equal(context.newInputs.length,1);assert.equal(modelContext(turns,turns[2]).repeated.length,0);
 const incomplete=messageBoundaries(rows.map(x=>x.seq===3?{...x,omissions:1}:x),"model");assert.equal(modelContext(incomplete,incomplete[1]).repeated.length,0);
 assert.equal(roleLabel("user"),"Model input (user role)");assert.equal(contentDescription([{type:"function_call",name:"consult_architect",arguments:{}}]),"Tool call: consult_architect");
});
