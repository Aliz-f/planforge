import {useCallback,useState,type FormEvent} from "react";
import {Link} from "react-router";
import type {RunSummary} from "../../api/generated";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {ReadableIdentity,LocalDateTime} from "../../components/ui/ReadableIdentity";
import {displayDuration,displayStatus,compactIdentity} from "../../components/ui/format";
import {ReadableDetails,fieldLabel} from "../../components/ui/ReadableDetails";
import {runPath,validIdentity} from "../../app/routeIdentity.mjs";
import {terminalStates} from "../execution/evidence";
import {downloadText} from "../roadmap/SaveExport";
import {planJson,planMarkdown} from "../roadmap/model";
import {api,useRead} from "./data";
import {ReadState,inputStyle,linkStyle} from "./Shared";
import {compareRecordedPlans,readComparedRun,recordedMetrics,type ComparedRun} from "./historyModel";
export function RunComparison({rows}:{rows:RunSummary[]}){
  const [before,setBefore]=useState(""),[after,setAfter]=useState(""),[selection,setSelection]=useState<{before:string;after:string}|null>(null);
  const valid=validIdentity(before)&&validIdentity(after)&&before!==after;
  const terminal=rows.filter(r=>terminalStates.has(r.state));
  function submit(e:FormEvent){e.preventDefault();if(valid)setSelection({before,after});}
  return <details className="mt-4 rounded-lg border border-line bg-white p-3"><summary className="cursor-pointer font-semibold">Compare retained runs</summary><p className="mt-2 text-xs text-slate">Choose two different exact terminal run IDs, from this page or another retained page. This is diagnostic comparison only; it never creates or saves a plan.</p><form className="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_auto] sm:items-end" onSubmit={submit}><label className="text-xs font-semibold">Before run ID<input list="comparison-run-ids" className={inputStyle} value={before} onChange={e=>{setBefore(e.target.value);setSelection(null);}} maxLength={64}/></label><label className="text-xs font-semibold">After run ID<input list="comparison-run-ids" className={inputStyle} value={after} onChange={e=>{setAfter(e.target.value);setSelection(null);}} maxLength={64}/></label><datalist id="comparison-run-ids">{terminal.map(r=><option key={r.run_id} value={r.run_id}>{compactIdentity(r.run_id)} · {displayStatus(r.state)}</option>)}</datalist><Button type="submit" disabled={!valid}>Compare exact runs</Button></form>{selection&&<Comparison key={selection.before+":"+selection.after} before={selection.before} after={selection.after}/>}</details>;
}
function Comparison({before,after}:{before:string;after:string}){
  const load=useCallback((signal:AbortSignal)=>Promise.all([readComparedRun(api,before,signal),readComparedRun(api,after,signal)]),[before,after]);
  const {state,refresh}=useRead(load,"compare-runs:"+before+":"+after);
  return <div className="mt-3"><ReadState state={state} refresh={refresh}>{([a,b])=><ComparisonContent before={a} after={b}/>}</ReadState></div>;
}
function ComparisonContent({before,after}:{before:ComparedRun;after:ComparedRun}){
  const [limit,setLimit]=useState(12),a=recordedMetrics(before.detail),b=recordedMetrics(after.detail);
  const changes=before.plan&&after.plan?compareRecordedPlans(before.plan,after.plan):null;
  const metric=(key:keyof typeof a,n:number|null)=>key==="wall_duration_ms"?displayDuration(n):n===null?"Unavailable":n.toLocaleString("en-US");
  return <div className="space-y-3"><div className="grid gap-3 sm:grid-cols-2">{[before,after].map((x,i)=><Card key={x.detail.run.run_id} className="min-w-0 p-3"><h3 className="font-semibold">{i?"After":"Before"} · <ReadableIdentity value={x.detail.run.run_id} label="run ID"/></h3><p className="mt-1 text-xs text-slate">{x.detail.run.project_id??"Standalone"} · {displayStatus(x.detail.run.state)} · {displayStatus(x.detail.run.capture_mode)}</p><p className="mt-1 text-xs text-slate"><LocalDateTime value={x.detail.run.created_at}/></p><Link className={linkStyle+" mt-2"} to={runPath({projectId:x.detail.run.project_id,runId:x.detail.run.run_id},"execution")!}>Inspect {i?"after":"before"} run</Link></Card>)}</div><div className="overflow-x-auto rounded-lg border border-line"><table className="min-w-[420px] w-full text-left text-xs"><thead className="bg-table-head"><tr>{["Recorded metric","Before","After"].map(x=><th key={x} className="p-2" scope="col">{x}</th>)}</tr></thead><tbody>{(Object.keys(a) as (keyof typeof a)[]).map(k=><tr key={k} className="border-t border-line"><th className="p-2" scope="row">{fieldLabel(k)}</th><td className="p-2">{metric(k,a[k])}</td><td className="p-2">{metric(k,b[k])}</td></tr>)}</tbody></table></div><p className="text-xs text-slate">Only recorded metrics are used. Missing measurements are unavailable, not zero.</p>{changes===null?<p className="rounded-lg bg-canvas p-3 text-sm">One or both complete recorded plan artifacts are unavailable. Metrics only.</p>:<><h3 className="font-semibold">Recorded plan field changes</h3><p className="text-xs text-slate">Exact field/ID comparisons of diagnostic copies; not semantic equivalence or saved revision history. IDs can have different meanings in independent plans.</p>{changes.length===0?<p className="text-sm">No differences in compared fields.</p>:changes.slice(0,limit).map((c,i)=><article key={i} className="rounded-lg border border-line p-3"><h4 className="mb-2 text-sm font-semibold">{fieldLabel(c.field)}{c.id?" · "+c.id:""} · {c.kind}</h4><div className="grid gap-2 md:grid-cols-2"><ReadableDetails title="Before" value={c.before}/><ReadableDetails title="After" value={c.after}/></div></article>)}{changes.length>limit&&<Button variant="secondary" onClick={()=>setLimit(n=>n+12)}>Show more changes</Button>}</>}{after.plan&&<div className="flex flex-wrap gap-2"><Button variant="secondary" onClick={()=>downloadText("recorded-"+after.detail.run.run_id+".json",planJson(after.plan!),"application/json")}>Download recorded plan JSON</Button><Button variant="secondary" onClick={()=>downloadText("recorded-"+after.detail.run.run_id+".md",planMarkdown(after.plan!),"text/markdown;charset=utf-8")}>Download recorded plan Markdown</Button></div>}</div>;
}
