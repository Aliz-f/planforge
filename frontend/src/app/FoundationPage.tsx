import { Link } from "react-router";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatePanel } from "@/components/ui/StatePanel";

export function FoundationPage() {
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7">
    <PageHeader crumb="Workspace overview" title="Workspace overview" description="PlanForge local software planning workspace." />
    <div className="mt-4 grid gap-3 md:grid-cols-3">
      {[["Start new plan", "Describe a software idea and generate a roadmap.", "/planning/new"], ["Saved projects", "Continue the latest accepted revision.", "/#projects"], ["Past executions", "Inspect recorded execution evidence.", "/history"]].map(([title, detail, to]) => <Card key={title} className="flex min-h-[172px] flex-col p-4"><h2 className="text-lg font-semibold">{title}</h2><p className="mt-2 text-sm text-slate">{detail}</p><Link className="mt-auto rounded-lg bg-brand p-2 text-center text-sm font-semibold text-white" to={to}>Open</Link></Card>)}
    </div>
    <div id="projects" className="mt-4"><StatePanel type="error" title="Workspace data not connected" message="The typed API transport is implemented; Workspace views and actions will be connected in WEB.2E. No saved projects or execution results are being inferred." /></div>
    {import.meta.env.DEV && <p className="mt-4 text-sm text-slate">For design review only: <a className="font-semibold text-brand underline" href="/preview.html">open the isolated synthetic preview</a>.</p>}
  </section>;
}
export function DeferredView({ title, stage }: { title: string; stage: string }) {
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb={title} title={title} description={stage ? `Not connected yet — ${stage}.` : "This route does not exist."} /><div className="mt-4"><StatePanel type="error" title={stage ? "Not available in this foundation" : "Page not found"} message="No execution or persistence operation has been performed." /></div><Link to="/" className="mt-4 inline-block text-sm font-semibold text-brand underline">Return to workspace</Link></section>;
}
