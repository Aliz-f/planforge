import {ReadableIdentity,LocalDateTime} from "../../components/ui/ReadableIdentity";
import {useCallback,useEffect,useRef,useState,type FormEvent} from "react";
import {Link,useSearchParams} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {Badge} from "../../components/ui/Badge";
import {StatePanel} from "../../components/ui/StatePanel";
import {api,commands,PAGE_SIZE,projectIdentity,useKeyset,useRead} from "./data";
import {blocked,createBody} from "./commands";
import {inputStyle,KeysetNav,linkStyle,ReadState,useCommandState} from "./Shared";
import {projectPath,runPath,validIdentity} from "../../app/routeIdentity.mjs";
import {projectStats} from "../../api/adapters";
import type {WorkspaceInfo} from "../../api/client";

export function ProjectLibrary(){
  const [search,setSearch]=useSearchParams();
  const ids=search.getAll("project"),id=ids.length===1&&validIdentity(ids[0])?ids[0]:null;
  const [createOpen,setCreateOpen]=useState(false),detailPanel=useRef<HTMLDivElement>(null),focusDetails=useRef(false);
  useEffect(()=>{if(id&&focusDetails.current){focusDetails.current=false;detailPanel.current?.focus({preventScroll:true});detailPanel.current?.scrollIntoView({block:"nearest"});}},[id]);
  const load=useCallback((cursor:string|null,signal:AbortSignal)=>api.projects({limit:PAGE_SIZE,...(cursor?{after_id:cursor}:{})},signal),[]);
  const page=useKeyset(load,projectIdentity,"project-library");
  const command=useCommandState();
  const refreshPage=page.refresh;
  useEffect(()=>{if(command.phase==="operation"&&command.operation.status==="committed"){refreshPage();setCreateOpen(false);}},[command,refreshPage]);
  return <Card className="p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-semibold">Your projects</h2><p className="mt-2 text-xs text-slate">Current immutable revisions and linked accepted planning runs.</p></div><Button onClick={()=>setCreateOpen(v=>!v)}>{createOpen?"Close creation form":"Create project"}</Button></div>
    {createOpen&&<CreateProjectForm/>}
    {ids.length>0&&!id&&<StatePanel type="error" title="Invalid project selection" message="Select an exact project from the library."/>}
    <div className="mt-4 grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]"><div className="min-w-0"><KeysetNav {...page} label="Projects"/>
    <ReadState state={page.state} refresh={page.reset} emptyTitle="No saved projects on this page">{rows=><div className="mt-3 space-y-2">{rows.map(row=><article key={row.id} className={"min-w-0 rounded-lg border p-3 "+(id===row.id?"border-teal bg-teal-soft":"border-line bg-canvas")}><button type="button" aria-pressed={id===row.id} onClick={()=>{if(id===row.id){detailPanel.current?.focus();return;}focusDetails.current=true;const params=new URLSearchParams(search);params.set("project",row.id);setSearch(params);}} className="w-full min-w-0 text-left"><span className="block min-w-0 [overflow-wrap:anywhere] font-semibold">{row.name}</span><span className="mt-1 block text-xs text-slate">Revision {row.revision}{id===row.id?" · Selected project":""}</span><span className="mt-1 block text-xs text-slate"><LocalDateTime value={row.updated_at}/></span></button></article>)}</div>}</ReadState></div>
    <div ref={detailPanel} tabIndex={-1} role="region" aria-label="Project details" className="min-w-0 xl:sticky xl:top-4">{id?<ProjectDetail key={id} id={id}/>:<div className="rounded-lg border border-line bg-canvas p-4"><h3 className="font-semibold">Select a project</h3><p className="mt-2 text-sm text-slate">Choose a saved project to open its roadmap, continue planning, or compare revisions. Create a project if you want to keep a revision history.</p></div>}</div></div>
    <p className="mt-3 text-xs text-slate">Project snapshots and diagnostic executions are different records. Opening either never starts a run.</p>
  </Card>;
}
export function ProjectDetail({id}:{id:string}){
  const load=useCallback((signal:AbortSignal)=>api.project(id,signal),[id]);
  const {state,refresh}=useRead(load,"project:"+id);
  return <div className="min-w-0 rounded-lg border border-line p-4"><h3 className="break-words text-xs font-semibold text-slate">Selected project · <ReadableIdentity value={id} label="project ID"/></h3><Button className="mt-2" variant="secondary" onClick={refresh}>Refresh current revision</Button>
    <ReadState state={state} refresh={refresh}>{row=>{const stats=projectStats(row);return <div className="mt-3 space-y-2"><div className="flex flex-wrap items-center gap-2"><h3 className="min-w-0 max-w-full [overflow-wrap:anywhere] font-semibold">{row.name}</h3><Badge>Revision {row.revision}</Badge></div><p className="text-sm">{stats.requirementCount} requirements · {stats.taskCount} planned tasks · {Number.isFinite(stats.estimatedHours)?stats.estimatedHours.toLocaleString(undefined,{maximumFractionDigits:3})+" h estimated":"Effort unavailable"} · {row.architecture?.pattern??"Architecture unavailable"}</p><p className="break-words text-xs text-slate">Accepted run: {row.run_id?<ReadableIdentity value={row.run_id} label="run ID"/>:"None"}</p><div className="flex flex-wrap gap-2"><Link className="inline-flex min-h-9 items-center rounded-lg border border-brand bg-brand px-3 text-xs font-semibold text-white hover:bg-brand-dark" to={"/planning/new?context=project&project="+encodeURIComponent(row.id)}>Continue latest revision</Link><Link className={linkStyle} to={projectPath(row.id,row.revision)!}>Open saved roadmap</Link><Link className={linkStyle} to={"/history?project="+encodeURIComponent(row.id)}>Project runs</Link>{row.run_id&&<Link className={linkStyle} to={runPath({projectId:row.id,runId:row.run_id},"execution")!}>Inspect accepted run</Link>}{row.revision>0&&<Link className={linkStyle} to={"/projects/"+encodeURIComponent(row.id)+"/revisions/compare?before="+(row.revision-1)+"&after="+row.revision}>Compare revisions</Link>}</div></div>;}}</ReadState>
  </div>;
}
export function CreateProjectForm(){
  const get=useCallback((signal:AbortSignal)=>api.workspace(signal),[]);
  const {state,refresh}=useRead(get,"create-status");
  return <div className="mt-4 rounded-lg border border-line p-3"><h3 className="font-semibold">Create a saved project</h3><ReadState state={state} refresh={refresh}>{info=><CreateFields info={info} refresh={refresh}/>}</ReadState></div>;
}
function CreateFields({info,refresh}:{info:WorkspaceInfo;refresh:()=>void}){
  const [id,setId]=useState(""),[name,setName]=useState(""),[capture,setCapture]=useState<"detailed"|"metadata">(info.limits.capture_mode);
  const state=useCommandState(),locked=blocked(state)||state.phase==="operation";
  const effective=info.limits.capture_mode==="metadata"?"metadata":capture;
  const body=createBody(id,name,effective,info.limits);
  function submit(e:FormEvent){e.preventDefault();if(body&&info.idle&&!locked)void commands.create(body);}
  return <form className="mt-3 space-y-3" onSubmit={submit}><fieldset disabled={locked} className="space-y-3"><label className="block text-xs font-semibold">Project ID<input className={inputStyle} value={id} onChange={e=>setId(e.target.value)} maxLength={64} required placeholder="my-project"/></label><label className="block text-xs font-semibold">Project name<input className={inputStyle} value={name} onChange={e=>setName(e.target.value)} maxLength={200} required/></label><label className="block text-xs font-semibold">Evidence capture<select className={inputStyle} value={effective} onChange={e=>setCapture(e.target.value==="metadata"?"metadata":"detailed")}><option value="metadata">Metadata only</option>{info.limits.capture_mode==="detailed"&&<option value="detailed">Detailed</option>}</select></label></fieldset>
    <p className="text-xs text-slate">{info.idle?"Creates an empty revision; no planning run is started.":"Workspace busy. Refresh status after execution settles."}</p><div className="flex flex-wrap gap-2"><Button type="submit" disabled={!body||!info.idle||locked}>Create saved project</Button><Button variant="secondary" onClick={refresh}>Refresh status</Button></div></form>;
}
