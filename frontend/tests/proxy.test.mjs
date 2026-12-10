import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer, request } from "node:http";
import { localApiProxy, upstreamPort } from "../dev/localProxy.ts";
const listen=server=>new Promise(resolve=>server.listen(0,"127.0.0.1",()=>resolve(server.address().port)));
const close=server=>new Promise(resolve=>{server.closeAllConnections();server.close(resolve);});
const host="127.0.0.1:5173",origin="http://"+host;
function call(port,path,headers={},method="GET",body){
  return new Promise((resolve,reject)=>{
    const req=request({hostname:"127.0.0.1",port,path,method,headers:{Host:host,...headers}},res=>{const chunks=[];res.on("data",x=>chunks.push(x));res.on("end",()=>resolve({status:res.statusCode,headers:res.headers,body:Buffer.concat(chunks).toString()}));});
    req.on("error",reject);req.end(body);
  });
}
test("strict port selection never accepts a remote URL or dev-server loop",()=>{
  assert.equal(upstreamPort(undefined),8501);assert.equal(upstreamPort("8502"),8502);
  for(const raw of ["http://evil.invalid","5173","4173","0","65536","1e4","8501 "])assert.throws(()=>upstreamPort(raw));
});
test("proxy original Host/Origin checks, exact rewrite, bounded JSON and SSE",async()=>{
  const seen=[];
  const backend=createServer((req,res)=>{const chunks=[];req.on("data",x=>chunks.push(x));req.on("end",()=>{seen.push({url:req.url,headers:req.headers,body:Buffer.concat(chunks).toString()});if(req.url.includes("stream")){res.writeHead(200,{"content-type":"text/event-stream","x-accel-buffering":"no"});res.write(": keepalive\n\n");res.end("id: 1\nevent: page\ndata: {}\n\n");}else{res.writeHead(200,{"content-type":"application/json","access-control-allow-origin":"*","set-cookie":"bad=1"});res.end("{}");}});});
  const backendPort=await listen(backend),handler=localApiProxy(backendPort);
  const proxy=createServer((req,res)=>handler(req,res,()=>res.end("spa")));const port=await listen(proxy);
  try{
    for(const headers of [{Host:"evil.invalid"},{Origin:"https://evil.invalid"},{Origin:"null"},{"Sec-Fetch-Site":"cross-site"},{Host:"localhost:5173",Origin:origin},{Origin:[origin,origin]}]){
      const r=await call(port,"/api/v1/workspace",headers);assert.equal(r.status,403);
    }
    assert.equal((await call(port,"/api/v1/runs",{},"POST","{}")).status,403);
    assert.equal((await call(port,"/api/v1/runs",{Origin:origin,"X-PlanForge-CSRF":"abc","Content-Type":"text/plain"},"POST","{}")).status,415);
    assert.equal((await call(port,"/api/v1/runs",{Origin:origin,"X-PlanForge-CSRF":"abc","Content-Type":"application/json","Content-Length":131073},"POST","x".repeat(131073))).status,413);
    assert.equal((await call(port,"/api/v1/runs",{Origin:origin,"X-PlanForge-CSRF":"abc","Content-Type":"application/json"},"POST","x".repeat(131073))).status,413);
    assert.equal((await call(port,"/api/v1/unknown")).status,404);
    assert.equal((await call(port,"/api/v1/runs/r%2Fother")).status,400);
    assert.equal(seen.length,0);
    const r=await call(port,"/api/v1/runs",{Origin:origin,"X-PlanForge-CSRF":"exact-value","Content-Type":"application/json","Sec-Fetch-Site":"same-origin",Cookie:"not-forwarded",Authorization:"not-forwarded"},"POST",'{"x":1}');
    assert.equal(r.status,200);assert.equal(r.headers["cache-control"],"no-store");assert.equal(r.headers["access-control-allow-origin"],undefined);assert.equal(r.headers["set-cookie"],undefined);
    assert.equal(seen[0].headers.host,"127.0.0.1:"+backendPort);assert.equal(seen[0].headers.origin,"http://127.0.0.1:"+backendPort);assert.equal(seen[0].headers["x-planforge-csrf"],"exact-value");assert.equal(seen[0].headers.cookie,undefined);assert.equal(seen[0].headers.authorization,undefined);assert.equal(seen[0].body,'{"x":1}');
    const read=await call(port,"/api/v1/runs/r/stream?after_seq=1",{"Last-Event-ID":"1"});
    assert.equal(read.status,200);assert.equal(read.headers["content-type"],"text/event-stream");assert.match(read.body,/event: page/);assert.equal(seen[1].headers["last-event-id"],"1");
    assert.equal((await call(port,"/projects/p/runs/r/execution")).body,"spa");
  }finally{await close(proxy);await close(backend);}
});
