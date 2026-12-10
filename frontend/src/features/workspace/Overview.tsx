import {Link} from "react-router";
import {PageHeader} from "../../components/layout/PageHeader";
import {Card} from "../../components/ui/Card";
import {ProjectLibrary} from "./ProjectLibrary";
import {RunHistory} from "./History";
import {linkStyle} from "./Shared";
export function WorkspaceOverview(){
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb="Workspace overview" title="Workspace overview" description="Choose a project to continue, open a previous run, or generate a standalone plan."/>
    <div className="mt-4 grid gap-3 md:grid-cols-3">{[
      ["Start new plan","Describe a software idea and generate a new roadmap.","New planning request","/planning/new?context=standalone","bg-brand text-white border-brand"],
      ["Saved projects","Continue the latest revision and preserve accepted memory.","Open projects","/#projects","bg-teal text-white border-teal"],
      ["Past executions","Review exactly how an existing plan was produced.","Browse executions","/history","bg-brand text-white border-brand"]
    ].map(([title,detail,action,to,tone])=><Card key={title} className="flex min-h-[172px] flex-col p-4"><h2 className="text-lg font-semibold">{title}</h2><p className="mt-2.5 text-[13px] text-slate">{detail}</p><Link className={linkStyle+" mt-auto "+tone} to={to} onClick={()=>{if(to==="/#projects")document.getElementById("projects")?.scrollIntoView();}}>{action}</Link></Card>)}</div>
    <div id="projects" className="mt-3 scroll-mt-4"><ProjectLibrary/></div><div id="history" className="mt-3"><RunHistory/></div>
    {import.meta.env.DEV&&<p className="mt-4 text-xs text-slate"><a className="text-brand underline" href="/preview.html">Isolated design preview (synthetic only)</a></p>}
  </section>;
}
