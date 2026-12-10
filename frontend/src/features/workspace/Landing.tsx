import {useCallback} from "react";
import {Link,useLocation,useParams} from "react-router";
import {PageHeader} from "../../components/layout/PageHeader";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import {api,useRead} from "./data";
import {ReadState,linkStyle} from "./Shared";
import {routeIdentity,runPath,validIdentity} from "../../app/routeIdentity.mjs";
import type {RunIdentity} from "../../app/routeIdentity.mjs";
import {ApiFailure} from "../../api/client";

export function ExactRunLanding(){
  const location=useLocation(),identity=routeIdentity(location.pathname);
  const roadmap=/\/runs\/[^/]+\/roadmap(?:\/|$)/.test(location.pathname);
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb={roadmap?"Project Roadmap":"Execution Studio"} title={roadmap?"Project Roadmap":"Execution Studio"} description="Exact run identity and recorded state. Detailed views follow in WEB.3/4."/>
    {!identity?<StatePanel type="error" title="Invalid run identity" message="Open an exact retained run from history."/>:<RunDetails key={JSON.stringify(identity)} identity={identity} roadmap={roadmap}/>}<Link className={linkStyle+" mt-3"} to="/history">Run history</Link></section>;
}
function RunDetails({identity,roadmap}:{identity:RunIdentity;roadmap:boolean}){
  const load=useCallback(async(signal:AbortSignal)=>{
    const result=await api.run(identity.runId,signal);
    if(result.run.project_id!==identity.projectId)throw new ApiFailure(0,"identity_mismatch","This run does not belong to the requested project context.");
    return result;
  },[identity.runId,identity.projectId]);
  const {state,refresh}=useRead(load,"run:"+String(identity.projectId)+":"+identity.runId);
  return <Card className="mt-4 p-4"><Button variant="secondary" onClick={refresh}>Refresh recorded state</Button><ReadState state={state} refresh={refresh}>{data=><div className="mt-3 space-y-2 break-all text-sm"><h2 className="font-semibold">Run {data.run.run_id}</h2><p>Project: {data.run.project_id??"Standalone"}</p><p>Recorded state: {data.run.state} · Outcome: {data.run.outcome??"Unavailable"}</p><p>Capture: {data.run.capture_mode} · Journal: {data.run.journal_status}</p><p>Elapsed: {data.elapsed_ms===null?"Unavailable":data.elapsed_ms+" ms"}</p><p>Live pending: {data.live_pending?"Yes":"No"} · Operation settlement: {data.operation_settlement_unknown?"Unknown":"Not reported as unknown"}</p>{data.control&&<p>Session: {data.control.session_state}</p>}{data.successor_run_id&&<p>Separate recovery successor: <Link className="text-brand underline" to={runPath({projectId:data.run.project_id,runId:data.successor_run_id},"execution")!}>{data.successor_run_id}</Link></p>}<p>{data.result?"Live result available from backend; detailed display follows WEB.4.":"Live result unavailable. Retained evidence is separate."}</p><Link className={linkStyle} to={runPath(identity,roadmap?"execution":"roadmap")!}>{roadmap?"Execution Studio":"Project Roadmap"}</Link><p className="text-xs text-slate">This read-only landing does not start, retry, cancel or save a run. Detailed {roadmap?"roadmap":"execution"} views are not yet integrated.</p></div>}</ReadState></Card>;
}
export function ExactRevisionLanding(){
  const {projectId,revision}=useParams();
  const parsed=Number(revision),valid=validIdentity(projectId)&&typeof revision==="string"&&/^(0|[1-9][0-9]*)$/.test(revision)&&Number.isSafeInteger(parsed);
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb="Saved roadmap" title="Saved project roadmap" description="Immutable saved snapshot; detailed roadmap views follow in WEB.4."/>{valid&&projectId?<RevisionDetails key={projectId+":"+revision} id={projectId} revision={parsed}/>:<StatePanel type="error" title="Invalid revision" message="Choose an exact saved revision."/>}</section>;
}
function RevisionDetails({id,revision}:{id:string;revision:number}){
  const load=useCallback((signal:AbortSignal)=>api.revision(id,revision,signal),[id,revision]);
  const {state,refresh}=useRead(load,"revision:"+id+":"+revision);
  return <Card className="mt-4 p-4"><ReadState state={state} refresh={refresh}>{row=><div className="space-y-2 text-sm"><h2 className="font-semibold">{row.name} · revision {row.revision}</h2><p>{row.requirements.length} requirements · {row.tasks.length} tasks</p><p>Architecture: {row.architecture?.pattern??"Unavailable"}</p><p>Accepted run: {row.run_id??"None"}</p><div className="flex flex-wrap gap-2"><Link className={linkStyle} to={"/planning/new?context=project&project="+encodeURIComponent(id)}>Continue latest revision</Link>{row.run_id&&<Link className={linkStyle} to={runPath({projectId:id,runId:row.run_id},"execution")!}>Inspect linked run</Link>}<Link className={linkStyle} to={"/?project="+encodeURIComponent(id)+"#projects"}>Current project</Link></div><p className="text-xs text-slate">This snapshot is read-only and cannot authorize saving.</p></div>}</ReadState></Card>;
}
