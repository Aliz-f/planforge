import { Link } from "react-router";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatePanel } from "@/components/ui/StatePanel";

export function SelectionPage({ kind }: { kind: "execution" | "roadmap" }) {
  const execution = kind === "execution";
  const title = execution ? "Select a run" : "Select a plan";
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7">
    <PageHeader crumb={execution ? "Execution Studio" : "Project Roadmap"} title={title} description={execution ? "Choose an exact execution record to inspect." : "Choose an accepted run or an immutable saved project revision."}/>
    <div className="mt-4"><StatePanel type="empty" title={execution ? "No run selected" : "No plan selected"} message={execution ? "Open a run from the workspace or run history. Selecting a record does not start agents." : "Open a completed run or a saved roadmap from the workspace. Selecting a plan does not save or run agents."}/></div>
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
