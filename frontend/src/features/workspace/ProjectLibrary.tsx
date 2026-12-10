import {ReadableIdentity,LocalDateTime} from "../../components/ui/ReadableIdentity";
import {useCallback,useEffect,useState,type FormEvent} from "react";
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
  const [createOpen,setCreateOpen]=useState(false);
  const load=useCallback((cursor:string|null,signal:AbortSignal)=>api.projects({limit:PAGE_SIZE,...(cursor?{after_id:cursor}:{})},signal),[]);
  const page=useKeyset(load,projectIdentity,"project-library");
  const command=useCommandState();
  const refreshPage=page.refresh;
  useEffect(()=>{if(command.phase==="operation"&&command.operation.status==="committed"){refreshPage();setCreateOpen(false);}},[command,refreshPage]);
  return <Card className="p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-semibold">Your projects</h2><p className="mt-2 text-xs text-slate">Current immutable revisions and linked accepted planning runs.</p></div><Button onClick={()=>setCreateOpen(v=>!v)}>{createOpen?"Close creation form":"Create project"}</Button></div>
    {createOpen&&<CreateProjectForm/>}
    <div className="mt-3"><KeysetNav {...page} label="Projects"/></div>
    <ReadState state={page.state} refresh={page.reset} emptyTitle="No saved projects on this page">{rows=><div className="mt-3 space-y-3">{rows.map(row=><article key={row.id} className="rounded-[9px] border border-line bg-canvas p-3.5"><div className="flex flex-wrap items-center gap-2"><h3 className="min-w-0 max-w-full [overflow-wrap:anywhere] text-[17px] font-semibold">{row.name}</h3><Badge>Revision {row.revision}</Badge></div><p className="mt-1 break-words text-xs text-slate">ID: <ReadableIdentity value={row.id} label="project ID"/> · Updated <LocalDateTime value={row.updated_at}/></p><p className="mt-1 text-xs text-slate">{row.run_id?<>Accepted run <ReadableIdentity value={row.run_id} label="run ID"/></>:"No accepted planning run"}</p><div className="mt-3 flex flex-wrap gap-2"><Button variant="secondary" aria-pressed={id===row.id} onClick={()=>{const params=new URLSearchParams(search);params.set("project",row.id);setSearch(params);}}>View current project</Button><Link className={linkStyle} to={"/planning/new?context=project&project="+encodeURIComponent(row.id)}>Continue project</Link>{row.run_id&&<Link className={linkStyle} to={runPath({projectId:row.id,runId:row.run_id},"execution")!}>Review execution</Link>}</div></article>)}</div>}</ReadState>
    {ids.length>0&&!id&&<StatePanel type="error" title="Invalid project selection" message="Select an exact project from the library."/>}
    {id&&<ProjectDetail key={id} id={id}/>}
    <p className="mt-3 text-xs text-slate">Project snapshots and diagnostic executions are different records. Opening either never starts a run.</p>
  </Card>;
}
export function ProjectDetail({id}:{id:string}){
  const load=useCallback((signal:AbortSignal)=>api.project(id,signal),[id]);
  const {state,refresh}=useRead(load,"project:"+id);
  return <div className="mt-4 rounded-lg border border-line p-3"><h3 className="font-semibold">Selected project · {id}</h3><Button className="mt-2" variant="secondary" onClick={refresh}>Refresh current revision</Button>
    <ReadState state={state} refresh={refresh}>{row=>{const stats=projectStats(row);return <div className="mt-3 space-y-2"><div className="flex flex-wrap items-center gap-2"><h3 className="min-w-0 max-w-full [overflow-wrap:anywhere] font-semibold">{row.name}</h3><Badge>Revision {row.revision}</Badge></div><p className="text-sm">{stats.requirementCount} requirements · {stats.taskCount} planned tasks · {Number.isFinite(stats.estimatedHours)?stats.estimatedHours.toLocaleString(undefined,{maximumFractionDigits:3})+" h estimated":"Effort unavailable"} · {row.architecture?.pattern??"Architecture unavailable"}</p><p className="break-words text-xs text-slate">Accepted run: {row.run_id?<ReadableIdentity value={row.run_id} label="run ID"/>:"None"}</p><div className="flex flex-wrap gap-2"><Link className={linkStyle} to={projectPath(row.id,row.revision)!}>Open saved roadmap</Link><Link className={linkStyle} to={"/planning/new?context=project&project="+encodeURIComponent(row.id)}>Continue latest revision</Link><Link className={linkStyle} to={"/history?project="+encodeURIComponent(row.id)}>Project history</Link>{row.revision>0&&<Link className={linkStyle} to={"/projects/"+encodeURIComponent(row.id)+"/revisions/compare?before="+(row.revision-1)+"&after="+row.revision}>Compare revisions</Link>}</div></div>;}}</ReadState>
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
