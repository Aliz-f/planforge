import {ReadableIdentity} from "../../components/ui/ReadableIdentity";
import {useCallback,useEffect,useState,type FormEvent} from "react";
import {Link,NavLink,useParams,useLocation,useSearchParams} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import {Badge} from "../../components/ui/Badge";
import {routeIdentity,projectPath,runPath,validIdentity} from "../../app/routeIdentity.mjs";
import type {RunIdentity} from "../../app/routeIdentity.mjs";
import {api,useRead} from "../workspace/data";
import {inputStyle,linkStyle,ReadState,useCommandState} from "../workspace/Shared";
import {Metric} from "../execution/Components";
import {ReadableDetails,fieldLabel} from "../../components/ui/ReadableDetails";
import {readRunRoadmap,readSavedRoadmap,type RoadmapRead} from "./loader";
import {compareRevisions,revisionNumber,savedSchedule} from "./model";
import {Architecture,Overview,Requirements,Review,Tasks} from "./Views";
import {SaveExport,RevisionHistory,downloadText} from "./SaveExport";
import type {ProjectDetails} from "../../api/generated";

const tabs=[["overview","Overview"],["tasks","Task planner"],["requirements","Requirements"],["architecture","Architecture"],["review","Risks & review"],["save","Save & export"]] as const;
type Selection={kind:"run";identity:RunIdentity}|{kind:"saved";id:string;revision:number};
export function RoadmapWorkspace(){
  const {projectId,revision,view="overview"}=useParams(),loc=useLocation(),identity=routeIdentity(loc.pathname),rev=revisionNumber(revision);
  const selection:Selection|null=identity?{kind:"run",identity}:validIdentity(projectId)&&rev!==null?{kind:"saved",id:projectId,revision:rev}:null;
  if(!selection||!tabs.some(t=>t[0]===view))return <section className="p-8"><StatePanel type="error" title="Roadmap unavailable" message="Select an exact retained run or saved revision and supported roadmap view."/><Link className={linkStyle+" mt-3"} to="/">Workspace</Link></section>;
  return <SelectedRoadmap key={JSON.stringify(selection)} selection={selection} view={view}/>;
}
function SelectedRoadmap({selection,view}:{selection:Selection;view:string}){
  const kind=selection.kind,id=selection.kind==="saved"?selection.id:selection.identity.projectId,rev=selection.kind==="saved"?selection.revision:null,runId=selection.kind==="run"?selection.identity.runId:null;
  const load=useCallback((signal:AbortSignal)=>kind==="saved"?readSavedRoadmap(api,id!,rev!,signal):readRunRoadmap(api,{projectId:id,runId:runId!},signal),[kind,id,rev,runId]);
  const {state,refresh}=useRead(load,kind+":"+id+":"+rev+":"+runId);
  const command=useCommandState();
  useEffect(()=>{if(command.phase==="operation"&&command.operation.project_id===id)refresh();},[command,id,refresh]);
  const base=kind==="saved"?projectPath(id!,rev!)!:runPath({projectId:id,runId:runId!},"roadmap")!;
  return <div className="min-h-dvh min-w-0"><header className="border-b border-line bg-white px-5 pb-5 pt-16 lg:px-8 lg:pt-5"><div className="mx-auto max-w-[1180px]"><div className="flex flex-wrap justify-between gap-3"><div className="min-w-0"><p className="text-xs font-semibold uppercase text-teal">Development plan · exact source</p><h1 className="mt-1 text-2xl font-semibold">Project Roadmap</h1><p className="mt-1 break-words text-xs text-slate">{id??"Standalone"} · {kind==="saved"?"Saved revision "+rev:<>Run <ReadableIdentity value={runId} label="run ID"/></>}</p></div><div className="flex flex-wrap items-center gap-2">{kind==="run"&&<Link className={linkStyle} to={runPath({projectId:id,runId:runId!},"execution")!}>Execution evidence</Link>}<Link className={linkStyle} to={kind==="run"?(id?"/history?project="+encodeURIComponent(id):"/history"):("/?project="+encodeURIComponent(id!))}>{kind==="run"?"Back to runs":"Back to project"}</Link></div></div>
    <nav aria-label="Project Roadmap views" className="mt-4 flex flex-wrap gap-1 rounded-lg bg-canvas p-1">{tabs.map(([v,label])=><NavLink key={v} to={base+"/"+v} aria-current={view===v?"page":undefined} className={"rounded-md px-3 py-2 text-xs font-semibold "+(view===v?"bg-teal-soft text-teal":"text-slate hover:bg-white")}>{label}</NavLink>)}</nav></div></header>
    <section className="mx-auto max-w-[1180px] p-5 lg:p-8"><ReadState state={state} refresh={refresh}>{data=><RoadmapContent data={data} base={base} view={view} refresh={refresh}/>}</ReadState></section></div>;
}
function RoadmapContent({data,base,view,refresh}:{data:RoadmapRead;base:string;view:string;refresh:()=>void}){
  const plan=data.plan,detail=data.detail;
  if(!plan)return <div className="space-y-3"><StatePanel type="empty" title="Accepted roadmap unavailable" message={data.notice??"This run has no complete accepted plan. Inspect its actual recorded state or execution evidence."}/><Card className="space-y-2 p-4 text-sm"><p>Recorded state: {detail?.run.state??"Unavailable"} · outcome {detail?.run.outcome??"Unavailable"}</p>{detail?.result&&<><p>{detail.result.reason}</p><p>Next action: {detail.result.next_action}</p></>}{detail?.successor_run_id&&<Link className={linkStyle} to={runPath({projectId:detail.run.project_id,runId:detail.successor_run_id},"execution")!}>Inspect separate recovery successor</Link>}<div><Button variant="secondary" onClick={refresh}>Refresh actual result</Button></div>{detail&&<Link className={linkStyle} to={runPath({projectId:detail.run.project_id,runId:detail.run.run_id},"execution")!}>Inspect execution</Link>}</Card></div>;
  const source=plan.source==="live"?"Live accepted result":plan.source==="recorded"?"Recorded diagnostic copy":"Saved immutable revision";
  return <div className="space-y-4"><Card className="p-4"><div className="flex flex-wrap items-center gap-2"><Badge>{source}</Badge><h2 className="break-words font-semibold">{plan.source==="saved"?plan.name+" · revision "+plan.revision:plan.projectId??"Standalone plan"}</h2></div><p className="mt-2 break-words text-xs text-slate">Run: {plan.runId?<ReadableIdentity value={plan.runId} label="run ID"/>:"None"}{plan.projectId?<> · {plan.source==="saved"?"Snapshot":"Base"} revision {plan.revision??"Unavailable"} · Current project revision {data.current?.revision??"Unavailable"}</>:<> · Not linked to a saved project</>}</p><p className="mt-2 text-xs text-slate">{plan.source==="recorded"?"Redacted read-only diagnostic; redactions "+plan.redactions+", omissions "+plan.omissions+". Never save authority.":plan.source==="saved"?"Read-only immutable project data. Risk and review fields are not part of this snapshot.":"Accepted result from the live manager. Explicit save eligibility is checked separately."}</p><div className="mt-3 flex flex-wrap gap-2"><Button variant="secondary" onClick={refresh}>Refresh actual result</Button>{plan.projectId&&<Link className={linkStyle} to={"/planning/new?context=project&project="+encodeURIComponent(plan.projectId)}>Continue latest revision</Link>}{plan.runId&&<Link className={linkStyle} to={runPath({projectId:plan.projectId,runId:plan.runId},"execution")!}>Inspect linked run</Link>}{plan.projectId&&data.current&&<Link className={linkStyle} to={projectPath(plan.projectId,data.current.revision)!}>Current saved roadmap</Link>}{plan.projectId&&data.current&&data.current.revision>0&&<Link className={linkStyle} to={"/projects/"+plan.projectId+"/revisions/compare?before="+(data.current.revision-1)+"&after="+data.current.revision}>Compare revisions</Link>}</div></Card>
    {plan.source==="saved"&&plan.revision===0&&<StatePanel type="empty" title="Empty initial revision" message="No accepted planning run has been saved. Continue the latest revision to plan this project."/>}
    {view==="overview"&&<Overview plan={plan} base={base}/ >}{view==="tasks"&&<Tasks plan={plan}/ >}{view==="requirements"&&<Requirements plan={plan}/ >}{view==="architecture"&&<Architecture plan={plan}/ >}{view==="review"&&<Review plan={plan}/ >}{view==="save"&&<SaveExport data={data} plan={plan} refresh={refresh}/ >}</div>;
}

export function RevisionComparisonPage(){
  const {projectId}=useParams();
  if(!validIdentity(projectId))return <section className="p-8"><StatePanel type="error" title="Invalid project" message="Choose an exact saved project."/></section>;
  return <CompareProject key={projectId} id={projectId}/>;
}
function CompareProject({id}:{id:string}){
  const [params,setParams]=useSearchParams(),before=revisionNumber(params.get("before")),after=revisionNumber(params.get("after"));
  const valid=before!==null&&after!==null&&before<after&&params.getAll("before").length===1&&params.getAll("after").length===1;
  const load=useCallback((signal:AbortSignal)=>api.project(id,signal),[id]);
  const {state,refresh}=useRead(load,"compare-project:"+id);
  return <section className="mx-auto max-w-[1180px] space-y-4 p-5 pt-16 lg:p-8"><div><p className="text-xs font-semibold uppercase text-teal">Project Roadmap · Saved snapshots</p><h1 className="mt-2 text-2xl font-semibold">Compare immutable revisions</h1><p className="mt-2 break-words text-sm text-slate">Project {id} · exact stable-ID field comparisons, not semantic equivalence.</p></div>
    <ReadState state={state} refresh={refresh}>{current=><><ComparisonSelector key={params.toString()} before={before} after={after} latest={current.revision} onSelect={(b,a)=>setParams({before:String(b),after:String(a)})}/>{valid&&after!<=current.revision?<Comparison key={before+":"+after} id={id} before={before!} after={after!}/>:<StatePanel type="empty" title="Select two ordered revisions" message="Choose exact different revision numbers with before less than after."/>}<RevisionHistory key={id+":"+current.revision} projectId={id} latest={current.revision}/><Link className={linkStyle} to={"/planning/new?context=project&project="+id}>Continue latest revision</Link></>}</ReadState></section>;
}
function ComparisonSelector({before,after,latest,onSelect}:{before:number|null;after:number|null;latest:number;onSelect:(b:number,a:number)=>void}){
  const [b,setB]=useState(before===null?"":String(before)),[a,setA]=useState(after===null?"":String(after));
  const bn=revisionNumber(b),an=revisionNumber(a),valid=bn!==null&&an!==null&&bn<an&&an<=latest;
  function submit(e:FormEvent){e.preventDefault();if(valid)onSelect(bn,an);}
  return <Card className="p-4"><form onSubmit={submit} className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end"><label className="text-xs">Before revision<input className={inputStyle} value={b} inputMode="numeric" onChange={e=>setB(e.target.value)}/></label><label className="text-xs">After revision<input className={inputStyle} value={a} inputMode="numeric" onChange={e=>setA(e.target.value)}/></label><Button type="submit" variant="teal" disabled={!valid}>Compare exact snapshots</Button></form><p className="mt-2 text-xs text-slate">Latest known revision: {latest}</p></Card>;
}
function Comparison({id,before,after}:{id:string;before:number;after:number}){
  const load=useCallback(async(signal:AbortSignal)=>Promise.all([api.revision(id,before,signal),api.revision(id,after,signal)]),[id,before,after]);
  const {state,refresh}=useRead(load,"compare:"+id+":"+before+":"+after);
  return <ReadState state={state} refresh={refresh}>{([a,b])=><ComparisonContent before={a} after={b}/>}</ReadState>;
}
function ComparisonContent({before,after}:{before:ProjectDetails;after:ProjectDetails}){
  const changes=compareRevisions(before,after),[filter,setFilter]=useState(""),[limit,setLimit]=useState(20);
  const a=savedSchedule(before.tasks,before.capacity_hours),b=savedSchedule(after.tasks,after.capacity_hours);
  const effort=(row:ProjectDetails,schedule:ReturnType<typeof savedSchedule>)=>!row.tasks.length?0:schedule?.total_effort_hours??null;
  const first=effort(before,a),second=effort(after,b);
  const filtered=changes.filter(c=>!filter||c.field===filter);
  return <div className="space-y-4"><div className="grid gap-3 sm:grid-cols-3"><Metric label="Estimated effort change" value={first===null||second===null?"Unavailable":String(Number((second-first).toPrecision(12)))+" h"} note={(first??"Unavailable")+" → "+(second??"Unavailable")+" h"}/><Metric label="Requirement count change" value={after.requirements.length-before.requirements.length}/><Metric label="Task count change" value={after.tasks.length-before.tasks.length}/></div>
    <Card className="p-4"><h2 className="font-semibold">Changes between saved snapshots</h2><p className="mt-1 text-xs text-slate">Revision {before.revision} → {after.revision}. Changes reflect fields, not semantic equivalence.</p><div className="mt-3 flex flex-wrap gap-2">{[before,after].map(r=><div className="flex flex-wrap gap-2" key={r.revision}><Link className={linkStyle} to={projectPath(r.id,r.revision)!}>Open revision {r.revision} roadmap</Link>{r.run_id&&<Link className={linkStyle} to={runPath({projectId:r.id,runId:r.run_id},"execution")!}>Revision {r.revision} execution</Link>}</div>)}<Button variant="secondary" onClick={()=>downloadText("planforge-"+before.id+"-revision-"+before.revision+"-"+after.revision+".json",JSON.stringify({before,after,changes},null,2)+"\n","application/json")}>Download complete JSON comparison</Button></div><label className="mt-3 block text-xs">Filter fields<select className={inputStyle} value={filter} onChange={e=>{setFilter(e.target.value);setLimit(20);}}><option value="">All fields</option>{[...new Set(changes.map(c=>c.field))].map(f=><option key={f}>{f}</option>)}</select></label><div className="mt-3 space-y-3">{filtered.slice(0,limit).map((c,i)=><article key={c.field+":"+c.id+":"+i} className="rounded-lg border border-line p-3"><h3 className="mb-2 break-words text-sm font-semibold">{fieldLabel(c.field)}{c.id?" · "+c.id:""} · {c.kind}</h3><div className="grid gap-3 md:grid-cols-2"><ReadableDetails title="Before" value={c.before}/><ReadableDetails title="After" value={c.after}/></div></article>)}</div>{!filtered.length&&<p className="mt-3 text-sm text-slate">No matching field changes.</p>}{filtered.length>limit&&<Button className="mt-3" variant="secondary" onClick={()=>setLimit(n=>n+20)}>Show more changes</Button>}</Card></div>;
}
