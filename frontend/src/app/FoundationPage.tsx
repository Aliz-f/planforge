import { Link } from "react-router";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatePanel } from "@/components/ui/StatePanel";

export function DeferredView({ title, stage }: { title: string; stage: string }) {
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb={title} title={title} description={stage ? `Not connected yet — ${stage}.` : "This route does not exist."} /><div className="mt-4"><StatePanel type="error" title={stage ? "Not available in this foundation" : "Page not found"} message="No execution or persistence operation has been performed." /></div><Link to="/" className="mt-4 inline-block text-sm font-semibold text-brand underline">Return to workspace</Link></section>;
}
