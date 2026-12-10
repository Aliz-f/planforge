import {ReadableIdentity,LocalDateTime} from "../components/ui/ReadableIdentity";
import { Link } from "react-router";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatePanel } from "@/components/ui/StatePanel";
import {useCallback} from "react";
import {Card} from "@/components/ui/Card";
import {api,useRead} from "@/features/workspace/data";
import {ReadState,linkStyle} from "@/features/workspace/Shared";
import {runPath} from "./routeIdentity.mjs";

export function SelectionPage({ kind }: { kind: "execution" | "roadmap" }) {
  const execution = kind === "execution";
  const title = execution ? "Select a run" : "Select a plan";
  const load=useCallback((signal:AbortSignal)=>api.runs({limit:20},signal),[]);
  const {state,refresh}=useRead(load,"recent-selection:"+kind);
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7">
    <PageHeader crumb={execution ? "Execution Studio" : "Project Roadmap"} title={title} description={execution ? "Choose an exact execution record to inspect." : "Choose an accepted run or an immutable saved project revision."}/>
    <div className="mt-4"><StatePanel type="empty" title={execution ? "No run selected" : "No plan selected"} message={execution ? "Open a run from the workspace or run history. Selecting a record does not start agents." : "Open a completed run or a saved roadmap from the workspace. Selecting a plan does not save or run agents."}/></div>
    <Card className="mt-4 p-4"><h2 className="font-semibold">Recent retained {execution?"executions":"completed planning runs"}</h2><p className="mt-1 text-xs text-slate">Up to 20 recent journal records. Select an exact identity; availability and save eligibility are checked separately.</p><div className="mt-3"><ReadState state={state} refresh={refresh}>{rows=>{const visible=rows.filter(r=>execution||r.operation===null&&r.state==="completed"&&r.outcome==="complete");return visible.length?<ul className="divide-y divide-line">{visible.map(r=>{const path=runPath({projectId:r.project_id,runId:r.run_id},kind);return path?<li key={r.run_id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm"><div className="min-w-0 flex-1 break-words"><p className="font-semibold">{r.project_id??"Standalone"} · {r.state}</p><p className="text-xs text-slate">Run <ReadableIdentity value={r.run_id} label="run ID"/> · <LocalDateTime value={r.created_at}/></p></div><Link className={linkStyle} to={path}>{execution?"Inspect execution":"Open roadmap"}</Link></li>:null;})}</ul>:<p className="text-sm text-slate">No matching recent records. Use run history or saved projects for other exact records.</p>;}}</ReadState></div></Card>
    <div className="mt-4 flex flex-wrap gap-4 text-sm font-semibold text-brand">
      <Link to={execution ? "/history" : "/#projects"} className="underline">{execution ? "Open run history" : "Open saved projects"}</Link>
      <Link to="/" className="underline">Return to workspace</Link>
    </div>
  </section>;
}

export function NotFoundPage() {
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7">
    <PageHeader crumb="Page not found" title="Page not found" description="This route does not exist."/>
    <div className="mt-4"><StatePanel type="error" title="Page not found" message="No execution or persistence operation has been performed."/></div>
    <Link to="/" className="mt-4 inline-block text-sm font-semibold text-brand underline">Return to workspace</Link>
  </section>;
}
