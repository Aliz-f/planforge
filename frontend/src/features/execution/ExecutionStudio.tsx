import {ReadableIdentity} from "../../components/ui/ReadableIdentity";
import {Link,NavLink,useLocation,useParams} from "react-router";
import {routeIdentity,runPath} from "../../app/routeIdentity.mjs";
import type {RunIdentity} from "../../app/routeIdentity.mjs";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {StatePanel} from "../../components/ui/StatePanel";
import {Spinner} from "../../components/ui/Spinner";
import {linkStyle} from "../workspace/Shared";
import {useEvidence} from "./useEvidence";
import {Changes,EventExplorer,ExportCapture,Live,Messages,Metrics,Overview,Tools} from "./Views";

const views=[["overview","Overview"],["live","Live"],["events","Event stream"],["messages","Messages"],["tools","Tools & knowledge"],["changes","Changes & review"],["metrics","Metrics"],["export","Export & capture"]] as const;
export function ExecutionStudio(){
  const {view="overview"}=useParams(),loc=useLocation(),identity=routeIdentity(loc.pathname);
  if(!identity||!views.some(v=>v[0]===view))return <section className="p-8"><StatePanel type="error" title="Execution unavailable" message="Select an exact retained run and a supported view."/><Link className={linkStyle+" mt-3"} to="/history">Run history</Link></section>;
  return <Studio key={JSON.stringify(identity)} identity={identity} view={view}/>;
}
function Studio({identity,view}:{identity:RunIdentity;view:string}){
  const {evidence,refresh,resume}=useEvidence(identity);
  const run=evidence.page?.run??evidence.detail?.run;
  const base=runPath(identity,"execution")!,roadmap=runPath(identity,"roadmap")!;
  const props=run?{evidence,run,base}:null;
  return <div className="min-h-dvh min-w-0"><header className="border-b border-line bg-white px-5 pb-5 pt-16 lg:px-8 lg:pt-5"><div className="mx-auto max-w-[1180px]"><div className="flex flex-wrap justify-between gap-3"><div className="min-w-0"><p className="text-xs font-semibold uppercase text-brand">Exact execution evidence</p><h1 className="mt-1 text-2xl font-semibold">Execution Studio</h1><p className="mt-1 break-words text-xs text-slate">{identity.projectId??"Standalone"} · Run <ReadableIdentity key={identity.runId} value={identity.runId} label="run ID"/></p></div><div className="flex flex-wrap items-center gap-2"><Link className={linkStyle} to={roadmap}>Project Roadmap</Link><Link className={linkStyle} to={identity.projectId?"/history?project="+encodeURIComponent(identity.projectId):"/history"}>Back to runs</Link></div></div>
    {run&&<p className="mt-3 break-words text-sm">Recorded state: {run.state} · Outcome: {run.outcome??"Unavailable"} · Capture: {run.capture_mode} · Journal: {run.journal_status}</p>}
    <div className="mt-3 flex flex-wrap items-center gap-2 text-xs"><span role="status">{evidence.source} · cursor #{evidence.page?.cursor??0}{evidence.page?.more?" · more pages":""}</span><Button variant="secondary" onClick={refresh}>Refresh recorded state</Button>{evidence.error&&run&&<Button variant="secondary" onClick={resume}>Resume observation</Button>}</div>
    <nav aria-label="Execution Studio views" className="mt-4 flex flex-wrap gap-1 rounded-lg bg-canvas p-1">{views.map(([id,label])=><NavLink key={id} to={base+"/"+id} className={"rounded-md px-3 py-2 text-xs font-semibold "+(view===id?"bg-brand-soft text-brand":"text-slate hover:bg-white")} aria-current={view===id?"page":undefined}>{label}</NavLink>)}</nav></div></header>
    <section className="mx-auto max-w-[1180px] p-5 lg:p-8">{evidence.error&&<div className="mb-4"><StatePanel type="error" title="Evidence unavailable or paused" message={evidence.error}/></div>}{!props&&!evidence.error&&<Card className="grid min-h-32 place-items-center"><Spinner label="Loading exact execution"/></Card>}
    {props&&<>{view==="overview"&&<Overview {...props}/ >}{view==="live"&&<Live {...props}/ >}{view==="events"&&<EventExplorer events={evidence.events}/ >}{view==="messages"&&<Messages {...props}/ >}{view==="tools"&&<Tools {...props}/ >}{view==="changes"&&<Changes {...props}/ >}{view==="metrics"&&<Metrics {...props}/ >}{view==="export"&&<ExportCapture {...props}/ >}</>}
    </section></div>;
}
