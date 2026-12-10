import { Construction } from "lucide-react";
import { Link } from "react-router";
import { PageHeader } from "./PageHeader";
import { Card } from "@/components/ui/Card";

export function PlaceholderPage({ title, section }: { title: string; section: string }) {
  return (
    <div className="mx-auto max-w-[1208px] p-7">
      <PageHeader
        crumb={title}
        title={title}
        description="This workspace is reserved for a subsequent implementation phase."
      />
      <Card className="mt-5 grid min-h-72 place-items-center p-8 text-center">
        <div>
          <Construction className="mx-auto text-brand" size={28} />
          <p className="mt-3 font-semibold text-ink">{section} placeholder</p>
          <p className="mt-2 text-sm text-slate">
            No execution has been started and no project data has changed.
          </p>
          <Link
            className="mt-4 inline-block text-sm font-semibold text-brand hover:underline"
            to="/"
          >
            Return to workspace
          </Link>
        </div>
      </Card>
    </div>
  );
}
