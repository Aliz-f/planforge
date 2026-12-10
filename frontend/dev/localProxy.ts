import { request as httpRequest } from "node:http";
import type { IncomingMessage, ServerResponse } from "node:http";

const DEV_PORT=5173;
const MAX_BODY=128*1024;
const id="[A-Za-z0-9_-]{1,64}";
const routes=[
  ["GET",/^\/health$/],["GET",/^\/api\/v1\/(?:workspace|runs|projects|openapi\.json)$/],
  ["GET",new RegExp("^/api/v1/runs/"+id+"(?:/(?:events|stream|recorded-result|export))?$")],
  ["GET",new RegExp("^/api/v1/projects/"+id+"(?:/revisions/[0-9]{1,19})?$")],
  ["POST",/^\/api\/v1\/(?:runs|projects|journal\/purge)$/],
  ["POST",new RegExp("^/api/v1/runs/"+id+"/(?:answer|retry|cancel|save)$")],
  ["POST",new RegExp("^/api/v1/journal/"+id+"/delete$")],
] as const;
export function upstreamPort(raw:string|undefined):number {
  if(raw===undefined)return 8501;
  if(!/^[0-9]{1,5}$/.test(raw))throw Error("Invalid local API port");
  const p=Number(raw);if(p<1024||p>65535||p===DEV_PORT||p===4173)throw Error("Invalid local API port");return p;
}
function values(req:IncomingMessage,name:string):string[]{
  const out:string[]=[];for(let i=0;i<req.rawHeaders.length;i+=2)if(req.rawHeaders[i].toLowerCase()===name)out.push(req.rawHeaders[i+1]);return out;
}
function deny(res:ServerResponse,status:number,code:string,message:string){
  if(res.writableEnded||res.destroyed)return;
  if(res.headersSent){res.destroy();return;}
  res.writeHead(status,{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'"});
  res.end(JSON.stringify({error:{code,message}}));
}
export function localApiProxy(port:number){
  upstreamPort(String(port));
  const upstreamHost="127.0.0.1:"+port;
  return (req:IncomingMessage,res:ServerResponse,next:()=>void)=>{
    const target=req.url??"",path=target.split("?")[0];
    const hosts=values(req,"host"),origins=values(req,"origin"),sites=values(req,"sec-fetch-site");
    const host=hosts[0];
    if(hosts.length!==1||!["127.0.0.1:"+DEV_PORT,"localhost:"+DEV_PORT].includes(host))
      return deny(res,403,"host_denied","Untrusted local host.");
    if(origins.length>1||sites.length>1||(origins.length===1&&origins[0]!=="http://"+host)||sites.some(x=>x!=="same-origin"&&x!=="none"))
      return deny(res,403,"origin_denied","Untrusted origin.");
    if(!target.startsWith("/")||target.startsWith("//")||path.includes("\\")||path.split("/").some(p=>p==="."||p===".."))
      return deny(res,400,"invalid_path","Invalid local path.");
    if(path!=="/health"&&path!=="/api"&&!path.startsWith("/api/"))return next();
    if(path.includes("%"))return deny(res,400,"invalid_path","Invalid local API path.");
    const method=req.method??"";
    if(!routes.some(([m,re])=>(m===method||(method==="HEAD"&&m==="GET"))&&re.test(path)))return deny(res,404,"not_found","Local API route unavailable.");
    const headers:Record<string,string>={host:upstreamHost};
    if(origins.length===1)headers.origin="http://"+upstreamHost;
    if(sites.length===1)headers["sec-fetch-site"]=sites[0];
    for(const name of ["accept","last-event-id"]){const v=values(req,name);if(v.length>1)return deny(res,400,"invalid_header","Invalid local header.");if(v.length===1)headers[name]=v[0];}
    if(method==="POST"){
      const tokens=values(req,"x-planforge-csrf"),types=values(req,"content-type"),lengths=values(req,"content-length");
      if(origins.length!==1||tokens.length!==1||!tokens[0])return deny(res,403,"csrf_denied","Local write authorization required.");
      if(types.length!==1||types[0].split(";")[0].trim().toLowerCase()!=="application/json")return deny(res,415,"media_type","JSON request required.");
      if(lengths.length>1||lengths.some(v=>!/^\d+$/.test(v)||Number(v)>MAX_BODY))return deny(res,413,"body_limit","Request too large.");
      headers["x-planforge-csrf"]=tokens[0];headers["content-type"]=types[0];
      if(lengths.length)headers["content-length"]=lengths[0];
    }
    function forward(body?:Buffer) {
      if(req.aborted||res.destroyed)return;
      if(body)headers["content-length"]=String(body.length);
      const upstream=httpRequest({hostname:"127.0.0.1",port,path:target,method,headers,agent:false},response=>{
        const forwarded:Record<string,string|string[]>={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'"};
        for(const name of ["content-type","content-length","content-disposition","x-accel-buffering"]){
          const value=response.headers[name];if(value!==undefined)forwarded[name]=value;
        }
        res.writeHead(response.statusCode??503,forwarded);
        response.on("error",()=>res.destroy());response.pipe(res);
      });
      upstream.on("error",()=>deny(res,503,"unavailable","Local service unavailable; command outcome may be unknown."));
      upstream.setTimeout(120000,()=>upstream.destroy());
      req.on("aborted",()=>upstream.destroy());res.on("close",()=>{if(!res.writableEnded)upstream.destroy();});
      upstream.end(body);
    }
    if(method==="POST"){
      // Buffer only the bounded command body; do not dispatch a partial/oversized request.
      const chunks:Buffer[]=[];let bytes=0,invalid=false;
      req.on("data",(chunk:Buffer)=>{
        if(invalid)return;
        bytes+=chunk.length;
        if(bytes>MAX_BODY){invalid=true;chunks.length=0;deny(res,413,"body_limit","Request too large.");}
        else chunks.push(chunk);
      });
      req.on("error",()=>{invalid=true;});
      req.on("end",()=>{if(!invalid)forward(Buffer.concat(chunks,bytes));});
    }else{
      if(values(req,"transfer-encoding").length||values(req,"content-length").some(v=>v!=="0"))
        return deny(res,400,"invalid_request","Read request must not contain a body.");
      forward();
    }
  };
}
