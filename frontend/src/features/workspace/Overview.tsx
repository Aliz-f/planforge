import {Link,useLocation} from "react-router";
import {PageHeader} from "../../components/layout/PageHeader";
import {ProjectLibrary} from "./ProjectLibrary";
import {HistoryPanel} from "./History";
import {PlanningPanel} from "./Planning";
import {dashboardPanel} from "../../app/routeIdentity.mjs";
export function WorkspaceOverview(){
  const location=useLocation();
  const panel=dashboardPanel(location.pathname);
  const tabs=[{id:"projects",label:"Projects",to:"/"},{id:"runs",label:"Runs",to:"/history"},{id:"new",label:"New plan",to:"/planning/new?context=standalone"}];
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader title="Dashboard" description="Manage saved projects, start a plan, or open a previous run. Everything starts here."/>
    <nav aria-label="Dashboard views" className="mt-4 flex flex-wrap gap-2 rounded-lg border border-line bg-white p-1.5">{tabs.map(t=><Link key={t.id} to={t.to} aria-current={panel===t.id?"page":undefined} className={"rounded-md px-4 py-2 text-sm font-semibold "+(t.id==="new"?"ml-auto ":"")+(panel===t.id?"bg-brand-soft text-brand":t.id==="new"?"bg-brand text-white hover:bg-brand-dark":"text-slate hover:bg-canvas")}>{t.label}</Link>)}</nav>
    <div className="mt-4 min-w-0">{panel==="projects"?<div id="projects" className="scroll-mt-4"><ProjectLibrary/></div>:panel==="runs"?<HistoryPanel/>:<PlanningPanel/>}</div>
    {import.meta.env.DEV&&<p className="mt-4 text-xs text-slate"><a className="text-brand underline" href="/preview.html">Isolated design preview (synthetic only)</a></p>}
  </section>;
}
