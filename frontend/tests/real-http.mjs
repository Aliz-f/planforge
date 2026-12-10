import assert from "node:assert/strict";
import { createServer } from "vite";
import { PlanForgeApi, newSubmissionId } from "../src/api/client.ts";
import { EventAccumulator, observeRun, settled } from "../src/api/events.ts";
const compiled=process.env.PLANFORGE_TEST_COMPILED==="1";
const origin=compiled?"http://127.0.0.1:"+process.argv[2]:"http://127.0.0.1:5173";
process.env.PLANFORGE_UI_PORT=process.argv[2];
const server=compiled?null:await createServer({configFile:"vite.config.ts"});
try{
  await server?.listen();
  const api=new PlanForgeApi((url,init)=>fetch(origin+url,{...init,headers:{...init.headers,...(init.method==="POST"?{Origin:origin}:{}),"Sec-Fetch-Site":"same-origin"}}));
  const info=await api.workspace();assert.equal(info.provider_ready,true);assert.equal("csrf_token" in info,false);
  assert.equal((await api.health()).ready,true);
  const projects=await api.projects({limit:1});assert.equal(projects[0].id,"sample");
  assert.equal((await api.project("sample")).revision,0);
  assert.equal((await api.revision("sample",0)).id,"sample");
  assert.equal((await fetch(origin+"/api/v1/workspace",{headers:{Origin:"https://evil.invalid"}})).status,403);
  assert.equal((await fetch(origin+"/api/v1/runs",{method:"POST",headers:{Origin:origin,"Content-Type":"application/json"},body:"{}"})).status,403);
  assert.equal((await fetch(origin+"/api/v1/runs",{method:"POST",headers:{Origin:origin,"Content-Type":"application/json","X-PlanForge-CSRF":"wrong"},body:"{}"})).status,403);
  const refresh=await fetch(origin+"/projects/sample/runs/missing/execution");
  assert.equal(refresh.status,200);
  const html=await refresh.text();
  if(compiled){
    assert.match(html,/\/assets\/[\w-]+\.js/);assert.doesNotMatch(html,/src\/main\.tsx|preview\.html|csrf_token|synthetic-web2d-private/);
    const csp=refresh.headers.get("content-security-policy");
    assert.match(csp,/script-src 'self';/);assert.match(csp,/connect-src 'self';/);assert.doesNotMatch(csp,/script-src[^;]*unsafe|unsafe-eval/);
    const script=html.match(/src="(\/assets\/[\w-]+\.js)"/)[1];
    const asset=await fetch(origin+script);assert.equal(asset.status,200);assert.match(asset.headers.get("content-type"),/javascript/);
    assert.equal(asset.headers.get("content-security-policy"),"default-src 'none'; frame-ancestors 'none'");
    const head=await fetch(origin+script,{method:"HEAD"});assert.equal(head.status,200);assert.equal(head.headers.get("content-length"),asset.headers.get("content-length"));assert.equal(await head.text(),"");
    const pageHead=await fetch(origin+"/planning/new",{method:"HEAD"});assert.equal(pageHead.status,200);assert.equal(pageHead.headers.get("content-security-policy"),csp);assert.equal(await pageHead.text(),"");
    for(const path of ["/api/v1/missing","/health/missing","/preview.html","/src/main.tsx","/.env","/assets/missing-12345678.js","/assets/%2e%2e%2findex.html","/runs/bad.id/execution","/runs/x/execution/unknown","/missing-page"]){
      const response=await fetch(origin+path,{redirect:"manual"});assert.equal(response.status,404,path);assert.match(response.headers.get("content-type"),/application\/json/);assert.equal(response.headers.get("content-security-policy"),"default-src 'none'; frame-ancestors 'none'");
    }
    const denied=await fetch(origin+"/",{headers:{Origin:"https://evil.invalid"}});assert.equal(denied.status,403);assert.equal(denied.headers.get("content-security-policy"),"default-src 'none'; frame-ancestors 'none'");
    const health=await fetch(origin+"/health");assert.equal(health.headers.get("content-security-policy"),"default-src 'none'; frame-ancestors 'none'");
    console.log("Compiled HTTP: scoped CSP, real asset/HEAD, exact routes, JSON failures and denied origins.");
  }else assert.match(html,/src\/main\.tsx/);
  const body={request:"Synthetic transport run",capacity_hours:10,submission_id:newSubmissionId(),capture_mode:"metadata"};
  const first=await api.start(body),second=await api.start(body);
  assert.equal(first.accepted,true);assert.equal(second.run_id,first.run_id);
  await assert.rejects(api.start({...body,request:"Changed intent"}),e=>e.status===409);
  const state=new EventAccumulator(first.run_id);
  for await(const _ of observeRun(api,state,AbortSignal.timeout(30000)))void _;
  assert.ok(state.cursor>0);assert.ok(settled(state.page));
  const detail=await api.run(first.run_id);assert.equal(detail.run.run_id,first.run_id);assert.equal(detail.run.state,"incomplete");
  const list=await api.runs({limit:10});assert.equal(list.filter(r=>r.run_id===first.run_id).length,1);
  const page=await api.events(first.run_id,state.cursor);assert.equal(page.events.length,0);
  const resumed=await fetch(origin+"/api/v1/runs/"+first.run_id+"/stream",{headers:{"Last-Event-ID":String(state.cursor)}});
  assert.equal(resumed.status,200);assert.match(await resumed.text(),new RegExp("id: "+state.cursor+"\\n"));
  const file=await api.exportJournal(first.run_id,"json");const actual=await fetch("http://127.0.0.1:"+process.argv[2]+"/api/v1/runs/"+first.run_id+"/export?format=json");
  assert.equal(await file.text(),await actual.text());
  await assert.rejects(api.run("missing"),e=>e.status===404);
  await assert.rejects(api.save(first.run_id,{approved:true}),e=>e.status===409);
  console.log("Real HTTP integration passed: "+(compiled?"compiled same-origin":"local proxy")+", CSRF, exact read, start deduplication, SSE drain/reconnect, export equality, rejection, refresh.");
}finally{await server?.close();}
