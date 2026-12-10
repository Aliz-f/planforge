import {useCallback,useState,type FormEvent} from "react";
import {Link,useLocation,useSearchParams} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import {api,commands,PAGE_SIZE,projectIdentity,useKeyset,useRead} from "./data";
import {planningBody,blocked} from "./commands";
import {inputStyle,KeysetNav,ReadState,useCommandState} from "./Shared";
import {planningContext,validIdentity} from "../../app/routeIdentity.mjs";
import type {ProjectDetails} from "../../api/generated";
import type {WorkspaceInfo} from "../../api/client";

export function PlanningPanel(){
  const location=useLocation(),[params,setParams]=useSearchParams();
  const context=planningContext(location.search);
  const [choosing,setChoosing]=useState(false);
  const command=useCommandState();
  return <div className="max-w-[900px]">
      <Card className="p-4"><h2 className="text-xl font-semibold">Your project request</h2><p className="mt-2 text-xs text-slate">Describe a new standalone idea, or continue a saved project. Review the roadmap and execution after generation. Saving a project revision always requires explicit approval.</p>
        <div className="mt-4"><p className="mb-2 text-xs font-semibold">Planning context</p><div className="grid grid-cols-2 gap-2"><Button aria-pressed={context.valid&&!context.projectId&&!choosing} variant={context.valid&&!context.projectId&&!choosing?"primary":"secondary"} disabled={blocked(command)} onClick={()=>{setChoosing(false);setParams({context:"standalone"});}}>Standalone</Button><Button aria-pressed={choosing||!!(context.valid&&context.projectId)} variant={choosing||context.valid&&context.projectId?"primary":"secondary"} disabled={blocked(command)} onClick={()=>setChoosing(v=>!v)}>Existing project</Button></div></div>
        {choosing&&<ProjectChooser onChoose={id=>{setChoosing(false);setParams({context:"project",project:id});}}/>}
        {!context.valid?<div className="mt-3"><StatePanel type="error" title="Invalid planning context" message="Select a standalone request or a valid exact project."/></div>:choosing?<p className="mt-3 text-xs text-slate">Select an exact project before generating.</p>:<PlanningLoader key={params.toString()} projectId={context.projectId}/>}
      </Card>
    </div>;
}
function ProjectChooser({onChoose}:{onChoose:(id:string)=>void}){
  const load=useCallback((cursor:string|null,signal:AbortSignal)=>api.projects({limit:PAGE_SIZE,...(cursor?{after_id:cursor}:{})},signal),[]);
  const page=useKeyset(load,projectIdentity,"planning-project-chooser");
  const [exact,setExact]=useState("");
  return <div className="mt-3 rounded-lg border border-line p-3"><KeysetNav {...page} label="Choose project"/><ReadState state={page.state} refresh={page.reset} emptyTitle="No saved projects on this page">{rows=><div className="mt-2 space-y-1">{rows.map(row=><Button key={row.id} className="w-full justify-start" variant="secondary" onClick={()=>onChoose(row.id)}>{row.name} · revision {row.revision} · {row.id}</Button>)}</div>}</ReadState><form className="mt-3 flex flex-wrap items-end gap-2" onSubmit={e=>{e.preventDefault();if(validIdentity(exact))onChoose(exact);}}><label className="text-xs font-semibold">Exact project ID<input className={inputStyle} value={exact} onChange={e=>setExact(e.target.value)} maxLength={64}/></label><Button type="submit" variant="secondary" disabled={!validIdentity(exact)}>Select project</Button></form><div className="mt-3 rounded-lg bg-canvas p-3 text-xs"><p>To save and continue project revisions, first create a saved project in your workspace. For a one-time plan, choose Standalone above.</p><Link className="mt-2 inline-block font-semibold text-brand underline" to="/#projects">Create or browse saved projects</Link></div></div>;
}
function PlanningLoader({projectId}:{projectId:string|null}){
  const get=useCallback(async(signal:AbortSignal)=>{
    const info=await api.workspace(signal);
    const project=projectId?await api.project(projectId,signal):null;
    return {info,project};
  },[projectId]);
  const {state,refresh}=useRead(get,"planning:"+String(projectId));
  return <ReadState state={state} refresh={refresh}>{({info,project})=><PlanningForm info={info} project={project}/>}</ReadState>;
}
function PlanningForm({info,project}:{info:WorkspaceInfo;project:ProjectDetails|null}){
  const [request,setRequest]=useState(""),[hours,setHours]=useState(""),[critic,setCritic]=useState(false),[interactive,setInteractive]=useState(false),[capture,setCapture]=useState<"detailed"|"metadata">(info.limits.capture_mode);
  const [submitted,setSubmitted]=useState(false);
  const command=useCommandState(),locked=blocked(command)||command.phase==="accepted";
  const effective=info.limits.capture_mode==="metadata"?"metadata":capture;
  const draft=planningBody({request,hours,critic,interactive,capture:effective,projectId:project?.id??null},info.limits);
  function submit(e:FormEvent){e.preventDefault();if(draft&&!locked&&info.provider_ready&&!(submitted&&command.phase==="idle")){setSubmitted(true);void commands.start(draft);}}
  const change=()=>setSubmitted(false);
  return <form className="mt-3.5 space-y-3.5" onSubmit={submit}>
    <div className="rounded-lg border border-line bg-canvas p-3 text-sm break-words">{project?project.name+" · current revision "+project.revision:"Standalone plan · not linked to a saved project"}</div>
    <fieldset disabled={locked} className="space-y-3.5">
      <label className="block text-xs font-semibold">Goal, mandatory features and constraints<textarea className={inputStyle+" mt-1 min-h-[140px] resize-y"} value={request} onChange={e=>{change();setRequest(e.target.value);}} required placeholder="Describe the software you want to build…"/></label>
      <p className="text-xs text-slate">{Array.from(request).length} / {Math.min(info.limits.max_input_chars,32000)} characters · Check that the request describes one coherent project before submitting.</p>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <label className="block text-xs font-semibold">Available effort (hours)<input type="number" step="any" required className={inputStyle} value={hours} onChange={e=>{change();setHours(e.target.value);}} placeholder="Hours"/></label>
        <label className="block text-xs font-semibold"><span className="block mb-2">Independent review</span><input type="checkbox" checked={critic} onChange={e=>{change();setCritic(e.target.checked);}}/> Critic enabled</label>
        <label className="block text-xs font-semibold"><span className="block mb-2">Clarification</span><input type="checkbox" checked={!project&&interactive} disabled={!!project} onChange={e=>{change();setInteractive(e.target.checked);}}/> {project?"Unavailable":"Interactive"}</label>
        <label className="block text-xs font-semibold">Evidence capture<select className={inputStyle} value={effective} onChange={e=>{change();setCapture(e.target.value==="metadata"?"metadata":"detailed");}}><option value="metadata">Metadata only</option>{info.limits.capture_mode==="detailed"&&<option value="detailed">Detailed</option>}</select></label>
      </div>
    </fieldset>
    <div className="rounded-lg bg-brand-soft p-3 text-xs"><p className="font-semibold text-brand">{project?"Selected project continuation":"Standalone planning context"}</p><p className="mt-1 text-slate">{project?"The displayed revision is a read-time hint. The native manager uses the latest accepted revision and disables interactive clarification.":"This run is independent and cannot be saved as project memory. Enable interactive clarification when goals are ambiguous or conflicting; choose Existing project for persistent memory."}</p></div>
    {!info.provider_ready&&<div role="alert" className="text-sm">Supported local provider not configured. Configure it outside this UI, then reopen or reload this form.</div>}
    {!draft&&<p className="text-xs text-slate">Enter a nonblank request within the backend character limit and a finite positive effort in hours.</p>}
    <Button className="w-full" type="submit" disabled={!draft||locked||!info.provider_ready||submitted&&command.phase==="idle"}>{command.phase==="pending"?"Submitting…":"Generate plan"}</Button>
    {submitted&&command.phase==="accepted"&&<p className="text-xs text-slate">Open the admitted run above. Starting another plan requires an explicit new request.</p>}
    {submitted&&command.phase==="idle"&&<Button variant="secondary" className="w-full" onClick={()=>{setRequest("");setHours("");setCritic(false);setInteractive(false);setSubmitted(false);}}>Prepare a new request</Button>}
  </form>;
}
