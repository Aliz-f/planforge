import {useEffect,useState,useCallback} from "react";
import {Link} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {inputStyle,linkStyle,ReadState,useCommandState} from "../workspace/Shared";
import {api,commands,useRead} from "../workspace/data";
import {canSave,saveSlotAvailable} from "../workspace/commands";
import {runPath,projectPath} from "../../app/routeIdentity.mjs";
import {revisionNumber,planJson,planMarkdown,taskCsv,type Roadmap} from "./model";
import type {RoadmapRead} from "./loader";

export function downloadText(filename:string,text:string,type:string){
  const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);
  try{const a=document.createElement("a");a.href=url;a.download=filename;a.click();}
  finally{setTimeout(()=>URL.revokeObjectURL(url),1000);}
}
export function SaveExport({data,plan,refresh}:{data:RoadmapRead;plan:Roadmap;refresh:()=>void}){
  const state=useCommandState(),[approved,setApproved]=useState(false);
  const eligible=plan.source==="live"&&data.detail!==null&&canSave(data.detail,data.current);
  useEffect(()=>{setApproved(false);},[plan.runId,plan.revision,eligible]);
  const locked=!plan.runId||!saveSlotAvailable(state,{runId:plan.runId,projectId:plan.projectId});
  const prefix="planforge-"+(plan.source==="saved"?plan.projectId+"-revision-"+plan.revision:plan.runId);
  return <div className="space-y-4"><div className="grid gap-4 lg:grid-cols-2"><Card className="p-4"><h2 className="font-semibold">Save accepted project plan</h2><p className="mt-2 text-sm">Source: {plan.source==="live"?"Live accepted result":plan.source==="recorded"?"Recorded diagnostic copy":"Saved immutable revision"}</p><p className="mt-2 text-sm">Project: {plan.projectId??"Standalone"} · {plan.source==="saved"?"Snapshot":"Base"} revision: {plan.revision??"Unavailable"}</p><p className="mt-2 text-sm">Current saved revision: {data.current?.revision??"Unavailable"}</p>{eligible?<><p className="mt-2 text-xs text-slate">This requests the exact accepted result be saved as revision {plan.revision!+1}. The backend still checks the native receipt, expected revision and current eligibility at dispatch.</p><label className="mt-4 flex items-start gap-2 text-sm"><input type="checkbox" checked={approved} disabled={locked} onChange={e=>setApproved(e.target.checked)}/>I explicitly approve saving this exact accepted plan to the selected project.</label>{locked&&<p role="status" className="mt-2 text-xs text-slate">{state.phase==="pending"?"A command is in progress. Wait for its outcome.":state.phase==="unknown"?"Inspect and reconcile the uncertain command above before saving.":"Inspect and dismiss the other command notification before saving."}</p>}<Button variant="teal" className="mt-4" disabled={!approved||locked} onClick={()=>{if(eligible&&approved&&plan.projectId&&plan.runId&&plan.revision!==null){setApproved(false);void commands.save({runId:plan.runId,projectId:plan.projectId},plan.revision,true);}}}>Save approved plan</Button></>:<p className="mt-4 rounded-lg bg-canvas p-3 text-sm text-slate">{plan.source!=="live"?"Read-only source; no save authority.":!plan.projectId?"Standalone plans are not linked to saved project memory.":data.current&&plan.revision!==data.current.revision?"The project revision changed. Continue the latest revision instead of overwriting history.":"Live save authority is unavailable or the workspace is busy. Inspect the actual record and refresh."}</p>}<Button className="mt-3" variant="secondary" onClick={refresh}>Refresh save eligibility</Button></Card>
    <Card className="p-4"><h2 className="font-semibold">Export development plan</h2><p className="mt-2 text-xs text-slate">Local downloads from the selected exact source. JSON carries provenance; CSV guards formula-leading text. These exports do not save or run agents.</p><div className="mt-4 flex flex-wrap gap-2"><Button variant="secondary" onClick={()=>downloadText(prefix+".md",planMarkdown(plan),"text/markdown;charset=utf-8")}>Download Markdown</Button><Button variant="secondary" onClick={()=>downloadText(prefix+".json",planJson(plan),"application/json")}>Download plan JSON</Button><Button variant="secondary" onClick={()=>downloadText(prefix+"-tasks.csv",taskCsv(plan),"text/csv;charset=utf-8")}>Download task CSV</Button></div>{plan.runId&&<Link className={linkStyle+" mt-4"} to={runPath({projectId:plan.projectId,runId:plan.runId},"execution")!+"/export"}>Journal exports (separate)</Link>}</Card></div>
    {plan.projectId&&data.current&&<RevisionHistory key={plan.projectId+":"+data.current.revision} projectId={plan.projectId} latest={data.current.revision}/>}</div>;
}
export function RevisionHistory({projectId,latest}:{projectId:string;latest:number}){
  const [offset,setOffset]=useState(0),start=Math.max(0,latest-offset),count=Math.min(8,start+1);
  const revisions=Array.from({length:count},(_,i)=>start-i);
  return <Card className="p-4"><h2 className="font-semibold">Immutable revision history</h2><p className="mt-2 text-xs text-slate">Latest revision {latest}. Each link requests its exact immutable snapshot. No historical overwrite.</p><div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">{revisions.map(n=><Link className={linkStyle} key={n} to={projectPath(projectId,n)!}>Revision {n}</Link>)}</div><div className="mt-3 flex flex-wrap gap-2"><Button variant="secondary" disabled={offset===0} onClick={()=>setOffset(n=>Math.max(0,n-8))}>Newer revisions</Button><Button variant="secondary" disabled={start-count<0} onClick={()=>setOffset(n=>n+8)}>Older revisions</Button></div>{latest>0&&<Link className={linkStyle+" mt-3"} to={"/projects/"+encodeURIComponent(projectId)+"/revisions/compare?before="+(latest-1)+"&after="+latest}>Compare saved revisions</Link>}<RevisionJump projectId={projectId} latest={latest}/></Card>;
}
function RevisionJump({projectId,latest}:{projectId:string;latest:number}){
  const [value,setValue]=useState(""),n=revisionNumber(value);
  return <div className="mt-3 flex flex-wrap items-end gap-2"><label className="text-xs">Exact revision number<input className={inputStyle} value={value} inputMode="numeric" onChange={e=>setValue(e.target.value)}/></label>{n!==null&&n<=latest?<Link className={linkStyle} to={projectPath(projectId,n)!}>Open exact snapshot</Link>:<Button disabled variant="secondary">Open exact snapshot</Button>}</div>;
}
export function CurrentRevisionHistory({projectId}:{projectId:string}){
  const load=useCallback((signal:AbortSignal)=>api.project(projectId,signal),[projectId]);
  const {state,refresh}=useRead(load,"revision-history:"+projectId);
  return <ReadState state={state} refresh={refresh}>{row=><RevisionHistory key={row.revision} projectId={projectId} latest={row.revision}/>}</ReadState>;
}
