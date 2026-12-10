import {ReadableIdentity,LocalDateTime} from "../../components/ui/ReadableIdentity";
import {displayDuration,displayStatus} from "../../components/ui/format";
import {useCallback,useEffect,useState,type FormEvent} from "react";
import {Link,useSearchParams} from "react-router";
import {PageHeader} from "../../components/layout/PageHeader";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import {api,PAGE_SIZE,runIdentity,useKeyset} from "./data";
import {KeysetNav,ReadState,inputStyle,useCommandState} from "./Shared";
import {runPath,validIdentity} from "../../app/routeIdentity.mjs";

export function RunHistory({projectId=null,title="Recent planning sessions"}:{projectId?:string|null;title?:string}){
  const load=useCallback((cursor:string|null,signal:AbortSignal)=>api.runs({limit:PAGE_SIZE,...(cursor?{before_id:cursor}:{}),...(projectId?{project_id:projectId}:{})},signal),[projectId]);
  const page=useKeyset(load,runIdentity,"history:"+String(projectId));
  const command=useCommandState(),refreshPage=page.refresh;
  useEffect(()=>{if(command.phase==="accepted"||command.phase==="operation"||command.phase==="maintenance")refreshPage();},[command,refreshPage]);
  return <Card className="p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-semibold">{title}</h2><p className="mt-2 text-xs text-slate">Exact retained execution and memory-operation records. Dates use your browser time zone; select an identifier to reveal its full value. {projectId?"Project filter: "+projectId:"All projects and standalone runs."}</p></div><KeysetNav {...page} label="Execution history"/></div>
    <ReadState state={page.state} refresh={page.reset} emptyTitle="No execution records on this page">{rows=><div className="mt-3 overflow-x-auto rounded-lg border border-line"><table className="w-full min-w-[880px] text-left text-xs"><thead className="bg-table-head text-slate"><tr>{["Run / started","Project","State / outcome","Duration","Capture","Operation","Actions"].map(x=><th key={x} scope="col" className="p-2.5">{x}</th>)}</tr></thead><tbody>{rows.map((row,i)=><tr key={row.run_id} className={i%2?"bg-slate-50":"bg-white"}><td className="min-w-[170px] p-2.5"><span className="font-semibold">Run <ReadableIdentity value={row.run_id} label="run ID"/></span><div className="mt-1 text-slate"><LocalDateTime value={row.created_at}/></div></td><td className="max-w-32 break-words p-2.5">{row.project_id?<ReadableIdentity value={row.project_id} label="project ID"/>:"Standalone"}</td><td className="p-2.5"><span className={"inline-block rounded-full px-2 py-1 font-semibold "+(row.state==="completed"?"bg-teal-soft text-teal":row.state==="failed"?"bg-red-50 text-review":"bg-canvas text-slate")}>{displayStatus(row.state)}</span><div className="mt-1 text-slate">{displayStatus(row.outcome)}</div></td><td className="p-2.5"><span title={row.elapsed_ms===null?undefined:row.elapsed_ms+" ms"}>{displayDuration(row.elapsed_ms)}</span></td><td className="p-2.5">{displayStatus(row.capture_mode)}</td><td className="p-2.5">{row.operation?displayStatus(row.operation):"Planning"}</td><td className="p-2.5"><Link className="font-semibold text-brand underline" to={runPath({projectId:row.project_id,runId:row.run_id},"execution")!}>Inspect run</Link></td></tr>)}</tbody></table></div>}</ReadState>
    <div className="mt-3 rounded-lg bg-brand-soft p-3 text-xs">Historical copies are diagnostic; opening one never reruns agents or grants permission to save. <Link className="font-semibold text-brand underline" to="/settings">Explicit journal maintenance</Link>.</div></Card>;
}
export function HistoryPage(){
  const [params,setParams]=useSearchParams();
  const values=params.getAll("project"),id=values.length===1&&validIdentity(values[0])?values[0]:null;
  const invalid=values.length>0&&!id;
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb="Run history" title="Run history" description="Read and filter retained execution evidence."/><HistoryFilter key={params.toString()} initial={id??""} onApply={value=>setParams(value?{project:value}:{})}/>{invalid?<StatePanel type="error" title="Invalid project filter" message="Use a valid exact project ID or clear the filter."/>:<RunHistory key={String(id)} projectId={id} title="Recorded executions"/>}</section>;
}
function HistoryFilter({initial,onApply}:{initial:string;onApply:(value:string)=>void}){
  const [filter,setFilter]=useState(initial);
  function submit(e:FormEvent){e.preventDefault();if(!filter||validIdentity(filter))onApply(filter);}
  return <form className="my-3 flex flex-wrap items-end gap-2" onSubmit={submit}><label className="text-xs font-semibold">Filter by exact project ID<input className={inputStyle} value={filter} onChange={e=>setFilter(e.target.value)} maxLength={64}/></label><Button type="submit" disabled={!!filter&&!validIdentity(filter)}>Apply filter</Button><Button variant="secondary" onClick={()=>onApply("")}>All executions</Button></form>;
}
