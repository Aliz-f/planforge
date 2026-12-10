import {ReadableIdentity} from "../../components/ui/ReadableIdentity";
import {compactIdentity,displayDuration} from "../../components/ui/format";
import {useSyncExternalStore,useEffect,useState} from "react";
import {Link} from "react-router";
import {Button} from "../../components/ui/Button";
import {Card} from "../../components/ui/Card";
import {StatePanel} from "../../components/ui/StatePanel";
import {Spinner} from "../../components/ui/Spinner";
import {api,commands} from "./data";
import type {RunDetails} from "../../api/generated";
import {blocked} from "./commands";
import type {Load} from "./data";
import {runPath,projectPath} from "../../app/routeIdentity.mjs";

export const linkStyle="inline-flex min-h-9 items-center justify-center rounded-lg border border-line bg-white px-4 text-xs font-semibold text-ink hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-focus";
export const inputStyle="min-h-10 min-w-0 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/15";
export function useCommandState(){return useSyncExternalStore(commands.subscribe,commands.snapshot,commands.snapshot);}
export function PendingGuard(){
  const state=useCommandState();
  useEffect(()=>{
    if(!blocked(state))return;
    const warn=(event:BeforeUnloadEvent)=>{event.preventDefault();event.returnValue="";};
    window.addEventListener("beforeunload",warn);return ()=>window.removeEventListener("beforeunload",warn);
  },[state.phase]);
  return null;
}
export function CommandNotice(){
  const state=useCommandState();
  if(state.phase==="idle")return null;
  if(state.phase==="pending")return <Card className="mb-3 p-3" ><div role="status"><Spinner label={state.kind==="create"?"Creating project":state.kind==="save"?"Saving exact accepted plan":state.kind==="cancel"?"Requesting cooperative cancellation":state.kind==="delete"?"Deleting exact diagnostic journal":state.kind==="purge"?"Applying journal retention policy":"Submitting planning request"}/> Command in progress. Do not refresh or submit another command.</div></Card>;
  if(state.phase==="accepted")return <AdmissionNotice key={state.run.run_id} runId={state.run.run_id} projectId={state.projectId}/>;
  if(state.phase==="control")return <Card className="mb-3 p-3"><div role="status" className="break-all text-sm">Cancellation request returned. Recorded state: {state.run.run.state} · Run <ReadableIdentity value={state.run.run.run_id} label="run ID"/>. This does not guarantee remote provider processing stopped.</div><div className="mt-2 flex gap-2"><Link className={linkStyle} to={runPath({projectId:state.run.run.project_id,runId:state.run.run.run_id},"execution")!+"/live"}>Inspect exact run</Link><Button variant="secondary" onClick={()=>commands.dismiss()}>Dismiss</Button></div></Card>;
  if(state.phase==="operation")return <Card className="mb-3 p-3"><div role="status" className="text-sm break-all">Project operation: {state.operation.status}. Project {state.operation.project_id}. {state.operation.revision===null?"Revision unavailable.":"Revision "+state.operation.revision+"."} Journal <ReadableIdentity value={state.operation.journal_run_id} label="journal ID"/> ({state.operation.journal_status}). Stage: {state.operation.stage??"Unavailable"} · Error: {state.operation.error_code??"None reported"} · Write attempted: {state.operation.write_attempted?"Yes":"No"}.</div><div className="mt-2 flex flex-wrap gap-2">{state.operation.status==="committed"&&<Link className={linkStyle} to={"/?project="+encodeURIComponent(state.operation.project_id)+"#projects"}>Open project</Link>}{state.operation.status==="committed"&&state.operation.revision!==null&&<Link className={linkStyle} to={projectPath(state.operation.project_id,state.operation.revision)!}>Open saved revision</Link>}<Link className={linkStyle} to={runPath({projectId:state.operation.project_id,runId:state.operation.journal_run_id},"execution")!}>Inspect operation journal</Link><Button variant="secondary" onClick={()=>commands.dismiss()}>Dismiss</Button></div></Card>;
  if(state.phase==="maintenance")return <Card className="mb-3 p-3"><div role="status" className="break-all text-sm">{state.result.operation==="delete"?state.result.deleted?"Journal record deleted: "+state.result.run_id:"Record missing or protected; nothing deleted. "+state.result.run_id:"Retention applied: "+state.result.removed+" terminal journal records removed."} Saved project revisions are not deleted by journal maintenance.</div><Button className="mt-2" variant="secondary" onClick={()=>commands.dismiss()}>Dismiss</Button></Card>;
  if(state.phase==="rejected")return <Card className="mb-3 p-3"><div role="alert" className="text-sm">{state.message}</div><Button className="mt-2" variant="secondary" onClick={()=>commands.dismiss()}>Dismiss</Button></Card>;
  const observed=state.reconciliation;
  return <Card className="mb-3 p-4"><div role="alert" className="text-sm font-semibold">Command outcome unknown</div><p className="mt-1 text-sm">{state.message} No automatic retry. Keep this tab open: reloading loses the in-memory intent.</p>
    {state.target&&<p className="mt-2 text-sm break-all">Exact command target: <Link className="text-brand underline" to={runPath({projectId:state.target.projectId,runId:state.target.runId},"execution")!}>{state.target.runId}</Link>.</p>}
    {state.operation&&<p className="mt-2 text-sm break-all">Reported operation: {state.operation.status}; journal {state.operation.journal_run_id} ({state.operation.journal_status}). <Link className="text-brand underline" to={runPath({projectId:state.operation.project_id,runId:state.operation.journal_run_id},"execution")!}>Inspect linked journal</Link></p>}
    <div className="mt-3 flex flex-wrap gap-2"><Button variant="secondary" disabled={state.checking} onClick={()=>void commands.reconcile()}>{state.checking?"Inspecting…":"Inspect actual records"}</Button><Link to="/history" className={linkStyle}>Run history</Link></div>
    {observed&&<div className="mt-3 space-y-2 text-sm"><p>Workspace {observed.idle?"idle":"busy"}. Read results do not prove which command was admitted.</p>{state.kind==="create"&&<p>{observed.project? "Exact project exists at revision "+observed.project.revision+"; creation attribution is not established by this read.":"Exact project not found at time of read."}</p>}
      {state.kind==="save"&&<p className="break-all">Current project revision: {observed.project?.revision??"Unavailable"}. Expected next snapshot: {observed.revision?"revision "+observed.revision.revision+" linked to "+(observed.revision.run_id??"no run"):"Not retained at time of read"}. Inspect exact snapshot and operation evidence; do not repeat the write.</p>}
      {state.kind==="delete"&&<p>{observed.targetAbsent?"Exact journal record absent at time of read; deletion attribution is not established.":"Exact journal record still retained at time of read."}</p>}{observed.journalHealth&&<p>Observed journal record count: {observed.journalHealth.runs??"Unavailable"}. This read does not prove which records a previous purge removed.</p>}
      {state.operation&&<p>Linked journal: {observed.journal?observed.journal.run.state+" / "+(observed.journal.run.outcome??"Outcome unavailable"):"Not retained at time of read"}.</p>}{observed.target&&<p>Exact target state: {observed.target.run.state} · {observed.target.control?.session_state??"Control unavailable"}.</p>}<p>Recent matching history (up to 20 records):</p>{observed.runs.length===0?<p>No records returned.</p>:<ul className="max-h-40 overflow-auto space-y-1">{observed.runs.map(r=><li key={r.run_id}><Link className="break-all text-brand underline" to={runPath({projectId:r.project_id,runId:r.run_id},"execution")!}>{r.run_id}</Link> · {r.state}</li>)}</ul>}
      {["start","answer","retry"].includes(state.kind)&&<Button variant="secondary" onClick={()=>void commands.retrySameStart()}>Explicitly reconcile using the same submission ID</Button>}
      <p className="text-xs text-slate">Same-ID reconciliation can conflict after restart; retention limits deduplication. Never use a fresh ID to resolve a lost response. Project creation, saving, cancellation and journal maintenance are never replayed here.</p>
      <Button variant="secondary" disabled={!observed.idle} onClick={()=>{if(window.confirm("Release this unresolved command only after checking actual records? This does not establish whether the previous action committed."))commands.acknowledgeUnknown();}}>Acknowledge uncertainty and release</Button>
    </div>}
  </Card>;
}
export function ReadState<T>({state,refresh,children,emptyTitle="No records"}:{state:Load<T>;refresh:()=>void;children:(data:T)=>React.ReactNode;emptyTitle?:string}){
  if(state.kind==="loading")return <div className="grid min-h-32 place-items-center"><Spinner label="Loading actual records"/></div>;
  if(state.kind==="error")return <><StatePanel type="error" title="Data unavailable" message={state.message}/><Button className="mt-2" variant="secondary" onClick={refresh}>Refresh</Button></>;
  if(Array.isArray(state.data)&&state.data.length===0)return <StatePanel type="empty" title={emptyTitle} message="No records returned for this page." />;
  return <>{children(state.data)}</>;
}
export function KeysetNav({page,hasPrevious,hasNext,previous,next,reset,label}:{page:number;hasPrevious:boolean;hasNext:boolean;previous:()=>void;next:()=>void;reset:()=>void;label:string}){
  return <nav aria-label={label+" pagination"} className="flex flex-wrap items-center gap-2 text-xs"><Button variant="secondary" disabled={!hasPrevious} onClick={previous}>Previous</Button><span>Page {page}</span><Button variant="secondary" disabled={!hasNext} onClick={next}>Next</Button><Button variant="secondary" onClick={reset}>Refresh</Button></nav>;
}

// Read-only observation of the exact admitted run. Never dispatch or authorize a save.
function AdmissionNotice({runId,projectId}:{runId:string;projectId:string|null}){
  const [detail,setDetail]=useState<RunDetails|null>(null),[unavailable,setUnavailable]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();let timer:ReturnType<typeof setTimeout>;
    async function read(){
      try{
        const result=await api.run(runId,controller.signal);
        if(controller.signal.aborted)return;
        if(result.run.run_id!==runId||result.run.project_id!==projectId)throw Error("Run identity mismatch");
        setDetail(result);setUnavailable(false);
        if(["completed","incomplete","failed","timed_out","cancelled","interrupted"].includes(result.run.state)&&!result.live_pending&&!result.operation_settlement_unknown)return;
      }catch{if(controller.signal.aborted)return;setUnavailable(true);}
      timer=setTimeout(read,1500);
    }
    void read();return()=>{controller.abort();clearTimeout(timer);};
  },[runId,projectId]);
  const identity={projectId,runId},terminal=detail&&!detail.live_pending&&!detail.operation_settlement_unknown;
  const accepted=terminal&&detail.run.state==="completed"&&detail.result?.status==="complete"&&detail.result.validation.valid===true&&(!detail.result.critic_requested||detail.result.critic_review?.verdict==="approve");
  const label=unavailable?"Run observation unavailable — inspect exact record":!detail?"Request admitted. Run "+compactIdentity(runId):accepted?"Plan generated successfully":detail.run.state==="waiting_for_input"||detail.control?.session_state==="waiting_for_input"?"Clarification required":terminal&&["completed","incomplete","failed","timed_out","cancelled","interrupted"].includes(detail.run.state)?"Execution "+detail.run.state:"Execution in progress";
  return <Card className="mb-2 flex flex-wrap items-center justify-between gap-2 p-2.5"><div role="status" className="min-w-0 flex-1 text-sm"><strong>{label}</strong>{detail&&!unavailable&&<span className="ml-2 text-xs text-slate">Recorded state: {detail.run.state}{typeof detail.elapsed_ms==="number"?" · "+displayDuration(detail.elapsed_ms):""}</span>}{!detail&&!unavailable&&<p className="text-xs text-slate">Admission is not a completed plan.</p>}</div><div className="flex flex-wrap gap-2"><Link className={linkStyle} to={runPath(identity,"execution")!}>Open execution</Link>{accepted&&<Link className={linkStyle} to={runPath(identity,"roadmap")!}>Open roadmap</Link>}<Button variant="secondary" onClick={()=>commands.dismiss()}>Dismiss</Button></div></Card>;
}
