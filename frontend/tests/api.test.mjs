import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { generate } from "../scripts/generate-api.mjs";
import { PlanForgeApi, ApiFailure, newSubmissionId } from "../src/api/client.ts";
import { EventAccumulator, readFrames, observeRun, settled } from "../src/api/events.ts";
import { runRow, projectRow, projectStats } from "../src/api/adapters.ts";
import { schemas, operations } from "../src/api/generated.ts";
import { conforms } from "../src/api/validation.ts";

const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json"}});
const workspace={idle:true,journal:{runs:0},credential_configured:true,provider_ready:true,limits:{max_input_chars:1000,max_queued_runs:3,max_model_turns:10,max_tool_calls:20,max_revisions:3,run_timeout_seconds:60,max_clarification_questions:3,max_clarification_answer_chars:1000,max_clarification_rounds:2,capture_mode:"detailed"},csrf_token:"synthetic_local_csrf_token_12345"};
const start={request:"Synthetic plan",capacity_hours:10,submission_id:"a".repeat(32)};
const run={schema_version:1,run_id:"run_a",session_id:"session_a",project_id:null,parent_run_id:null,attempt:1,created_at:"2026-01-01",started_at:"2026-01-01",ended_at:null,state:"running",outcome:null,settings_snapshot:{},capture_mode:"metadata",journal_status:"ok",summary:null,used_bytes:0};
const event=(seq,extra={})=>({schema_version:1,run_id:"run_a",seq,timestamp_utc:"2026-01-01",elapsed_ms:0,kind:"request",actor:"application",span_id:null,parent_span_id:null,status:"info",payload:{omitted:"metadata_only"},redactions:0,omissions:1,...extra});
const artifact=(seq,extra={})=>({schema_version:1,run_id:"run_a",artifact_id:"artifact_"+seq,seq,kind:"candidate",validation_status:"draft",payload:{omitted:"metadata_only"},redactions:0,omissions:1,...extra});
const page=(events,cursor,extra={})=>({run,control:null,events,artifacts:[],cursor,more:false,status:{state:"running",control:null,live_pending:true,workspace_idle:false,operation_settlement_unknown:false,successor_run_id:null},...extra});
const terminal=p=>({...p,run:{...run,state:"incomplete",outcome:"incomplete"},status:{...p.status,state:"incomplete",live_pending:false,workspace_idle:true}});
const stream=(text)=>new ReadableStream({start(c){for(const chunk of [text.slice(0,7),text.slice(7,21),text.slice(21)])c.enqueue(new TextEncoder().encode(chunk));c.close();}});
test("OpenAPI generation is deterministic and covers all 19 operations",()=>{
  const doc=JSON.parse(readFileSync(new URL("../../docs/openapi.json",import.meta.url),"utf8"));
  assert.equal(generate(doc),readFileSync(new URL("../src/api/generated.ts",import.meta.url),"utf8"));
  assert.equal(Object.keys(operations).length,19);
  assert.throws(()=>generate({...doc,openapi:"3.0.0"}));
});
test("strict request and safe number validation",()=>{
  assert.equal(conforms(schemas.Start,start),true);
  for(const payload of [{...start,capacity_hours:true},{...start,capacity_hours:Infinity},{...start,extra:1},{...start,submission_id:"invalid"}])assert.equal(conforms(schemas.Start,payload),false);
  assert.equal(conforms(schemas.Consent,{approved:false}),false);
  assert.equal(conforms(schemas.WorkspaceStatus,{...workspace,journal:{runs:2**53}}),false);
  assert.match(newSubmissionId(),/^[a-f0-9]{32}$/);
});
test("workspace strips token; command exact body, same ID and no automatic retry",async()=>{
  const calls=[];
  const api=new PlanForgeApi(async(url,init)=>{calls.push({url,init});if(url.endsWith("workspace"))return json(workspace);throw new Error("transport lost");});
  await assert.rejects(api.start(start),e=>e.code==="csrf_required"&&!e.outcomeUnknown);
  const info=await api.workspace();assert.equal("csrf_token" in info,false);
  await assert.rejects(api.start(start),e=>e instanceof ApiFailure&&e.outcomeUnknown);
  assert.equal(calls.length,2);
  assert.equal(calls[1].url,"/api/v1/runs");
  assert.equal(calls[1].init.headers["X-PlanForge-CSRF"],workspace.csrf_token);
  assert.deepEqual(JSON.parse(calls[1].init.body),start);
  assert.equal(calls[1].init.redirect,"error");
  await assert.rejects(api.start(start),e=>e.outcomeUnknown); // explicit same-intent replay only
  assert.deepEqual(JSON.parse(calls[2].init.body),start);
  api.clearAuthorization();await assert.rejects(api.start(start),e=>e.code==="csrf_required");
  assert.equal(calls.length,3);
});
test("strict success response and safe failure, explicit save consent only",async()=>{
  const calls=[];
  const api=new PlanForgeApi(async(url,init)=>{calls.push({url,init});if(url.endsWith("workspace"))return json(workspace);if(url.endsWith("/save"))return json({error:{code:"outcome_unknown",message:"Inspect actual state."}},503);return json({run_id:"r"},202);});
  await api.workspace();
  await assert.rejects(api.start(start),e=>e.code==="invalid_response"&&e.outcomeUnknown);
  await assert.rejects(api.save("r",{approved:false}),e=>e.code==="invalid_request");
  await assert.rejects(api.save("r",{approved:true}),e=>e.code==="outcome_unknown"&&e.outcomeUnknown);
  assert.deepEqual(JSON.parse(calls.at(-1).init.body),{approved:true});
  assert.equal(calls.length,3);
});
test("exact query and path validation; missing or aliased records not substituted",async()=>{
  const calls=[];const api=new PlanForgeApi(async(url)=>{calls.push(url);if(url.includes("/events"))return json(page([],0));return json([]);});
  assert.deepEqual(await api.runs({limit:5,before_id:"r1",project_id:"p1"}),[]);
  assert.equal(calls[0],"/api/v1/runs?limit=5&before_id=r1&project_id=p1");
  await assert.rejects(api.events("other"),e=>e.code==="invalid_response");
  await assert.rejects(api.events("a/../b"),e=>e.code==="invalid_request");
  await assert.rejects(api.runs({limit:101}),e=>e.code==="invalid_request");
  assert.equal(calls.length,2);
});
test("adapters preserve missing duration, actual outcome and stable identities",()=>{
  assert.deepEqual(runRow({run_id:"r",project_id:null,parent_run_id:null,created_at:"t",state:"failed",outcome:"error",operation:null,elapsed_ms:null,capture_mode:"metadata"}),{runId:"r",projectId:null,parentRunId:null,createdAt:"t",state:"failed",outcome:"error",operation:null,elapsedMs:null,captureMode:"metadata"});
  assert.equal(projectRow({id:"p",name:"N",revision:0,updated_at:"t",run_id:null}).revision,0);
  assert.deepEqual(projectStats({requirements:[],tasks:[],capacity_hours:null}),{requirementCount:0,taskCount:0,estimatedHours:0,capacityHours:null});
});
test("cursor deduplication, gaps, artifact identity and atomic append",()=>{
  const state=new EventAccumulator("run_a");
  const p=page([event(1),event(2)],2,{artifacts:[artifact(2)]});
  state.append(p);state.append(p);assert.equal(state.events.length,2);assert.equal(state.artifacts.length,1);
  for(const bad of [
    page([event(4)],4),page([event(3,{run_id:"different"})],3),page([event(3)],4),
    page([event(3)],3,{artifacts:[artifact(2)]}),page([event(3)],3,{artifacts:[artifact(3,{artifact_id:"artifact_2"})]}),
    page([event(2,{payload:"changed"})],2),page([event(2)],2),page([],1)
  ]) {assert.throws(()=>state.append(bad),e=>e.code==="invalid_event_page");assert.equal(state.cursor,2);assert.equal(state.artifacts.length,1);}
  state.append(page([event(3)],3));assert.equal(state.cursor,3);
  assert.equal(settled(terminal(page([],3))),true);
  assert.equal(settled({...terminal(page([],3)),status:{...terminal(page([],3)).status,operation_settlement_unknown:true}}),false);
});
test("SSE parser handles split chunks, keepalive, multiline frames and truncated frame",async()=>{
  const frames=[];for await(const frame of readFrames(stream(": keepalive\r\n\r\nid: 1\r\nevent: page\r\ndata: one\r\ndata: two\r\n\r\n")))frames.push(frame);
  assert.deepEqual(frames,[{id:"1",kind:"page",data:"one\ntwo"}]);
  await assert.rejects(async()=>{for await(const _ of readFrames(stream("event: page\ndata: partial")))void _;},e=>e.code==="invalid_event_page");
});
test("stream reconnect and bounded polling resume exact last observed cursor",async()=>{
  const urls=[];const first=page([event(1)],1);const last=terminal(page([event(2)],2));
  const api=new PlanForgeApi(async(url)=>{
    urls.push(url);
    if(url.endsWith("stream?after_seq=0"))return new Response(stream("id: 1\nevent: page\ndata: "+JSON.stringify(first)+"\n\n"),{headers:{"content-type":"text/event-stream"}});
    if(url.includes("/stream"))throw new Error("closed");
    return json(last);
  });
  const state=new EventAccumulator("run_a"),controller=new AbortController(),sources=[];
  for await(const u of observeRun(api,state,controller.signal,{maxPolls:1}))sources.push(u.source);
  assert.deepEqual(sources,["stream","poll"]);assert.deepEqual(urls,["/api/v1/runs/run_a/stream?after_seq=0","/api/v1/runs/run_a/stream?after_seq=1","/api/v1/runs/run_a/events?after_seq=1"]);
  assert.equal(state.cursor,2);
});
test("invalid SSE frame cannot advance or trigger fallback",async()=>{
  const p=page([event(1)],1);let calls=0;
  const api=new PlanForgeApi(async()=>{calls++;return new Response(stream("id: 2\nevent: page\ndata: "+JSON.stringify(p)+"\n\n"),{headers:{"content-type":"text/event-stream"}});});
  const state=new EventAccumulator("run_a");
  await assert.rejects(async()=>{for await(const _ of observeRun(api,state,new AbortController().signal))void _;},e=>e.code==="invalid_event_page");
  assert.equal(state.cursor,0);assert.equal(calls,1);
});

 test("overlapping workspace reads cannot erase or roll back command authorization",async()=>{
  const pending=[],tokens=[];const api=new PlanForgeApi(async(url,init)=>{
    if(url.endsWith("workspace"))return new Promise((resolve,reject)=>pending.push({resolve,reject}));
    tokens.push(init.headers["X-PlanForge-CSRF"]);return json({run_id:"run_a",accepted:true},202);
  });
  const initial=api.workspace();pending.shift().resolve(json(workspace));await initial;
  const older=api.workspace(),newer=api.workspace();
  await api.start(start);assert.deepEqual(tokens,[workspace.csrf_token]);
  const next="new_synthetic_csrf_token_12345";pending[1].resolve(json({...workspace,csrf_token:next}));await newer;
  pending[0].resolve(json(workspace));await older;pending.length=0;
  await api.start(start);assert.equal(tokens.at(-1),next);
  const failed=api.workspace();pending.shift().reject(new Error("aborted read"));await assert.rejects(failed);
  await api.start(start);assert.equal(tokens.at(-1),next);
  const cleared=api.workspace();api.clearAuthorization();pending.shift().resolve(json(workspace));await cleared;
  await assert.rejects(api.start(start),e=>e.code==="csrf_required"&&!e.outcomeUnknown);
});
