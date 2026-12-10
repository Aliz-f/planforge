import {PageHeader} from "@/components/layout/PageHeader";
import {Card} from "@/components/ui/Card";
import {Spinner} from "@/components/ui/Spinner";
import {StatePanel} from "@/components/ui/StatePanel";
import {RunHistoryTable} from "@/preview/features/history/RunHistoryTable";
import {ProjectLibrary} from "@/preview/features/projects/ProjectLibrary";
import {NewPlanningRequest} from "@/preview/features/planning/NewPlanningRequest";
import {previewPlanForgeService} from "@/preview/services/planForgeService";
import type {PlanningRun,Project} from "@/preview/types/domain";
import {useEffect,useState} from "react";
import {Link,useLocation} from "react-router";
export function WorkspaceOverview(){
  const location=useLocation(),panel=location.pathname==="/planning/new"?"new":location.pathname==="/history"?"runs":"projects";
  const [projects,setProjects]=useState<Project[]|null>(null),[runs,setRuns]=useState<PlanningRun[]|null>(null),[error,setError]=useState(false);
  useEffect(()=>{let active=true;Promise.all([previewPlanForgeService.getProjects(),previewPlanForgeService.getRuns()]).then(([p,r])=>{if(active){setProjects(p.items);setRuns(r.items);}}).catch(()=>{if(active)setError(true);});return()=>{active=false;};},[]);
  const tabs=[{id:"projects",label:"Projects",to:"/"},{id:"runs",label:"Runs",to:"/history"},{id:"new",label:"New plan",to:"/planning/new?context=standalone"}];
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader title="Dashboard" description="Manage saved projects, start a plan, or open a previous run. Everything starts here."/><nav aria-label="Dashboard views" className="mt-4 flex flex-wrap gap-2 rounded-lg border border-line bg-white p-1.5">{tabs.map(t=><Link key={t.id} to={t.to} aria-current={panel===t.id?"page":undefined} className={"rounded-md px-4 py-2 text-sm font-semibold "+(t.id==="new"?"ml-auto ":"")+(panel===t.id?"bg-brand-soft text-brand":t.id==="new"?"bg-brand text-white hover:bg-brand-dark":"text-slate hover:bg-canvas")}>{t.label}</Link>)}</nav><div className="mt-4">{panel==="new"?<NewPlanningRequest/>:error?<StatePanel type="error" title="Preview data unavailable" message="The typed preview adapter could not be loaded."/>:panel==="projects"?(projects===null?<Card className="grid min-h-56 place-items-center"><Spinner label="Loading projects"/></Card>:<ProjectLibrary projects={projects}/>):runs===null?<Card className="grid min-h-56 place-items-center"><Spinner label="Loading runs"/></Card>:<RunHistoryTable runs={runs}/>}</div></section>;
}
