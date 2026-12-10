import { Card } from "@/components/ui/Card";
import type { JournalExportRequest } from "@/preview/types/execution";
import {
Info
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import {
Definition,
ExecutionExportPanel,
StatePill
} from "./components/ExecutionComponents";


export function ExportView({ roadmapPath }: { roadmapPath: string }) {
  const [notice, setNotice] = useState("");
  const exportPreview = (_request: JournalExportRequest) =>
    setNotice(
      "Backend export actions are unavailable in this preview. No run was started, retried, or saved.",
    );
  return (
    <div className="grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
      <div>
        <ExecutionExportPanel historical onExport={exportPreview} />
        {notice && (
          <div className="mt-3 rounded-lg border border-line bg-white p-3 text-[10px] text-slate">
            {notice}
          </div>
        )}
      </div>
      <div className="space-y-4">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Capture information</h2>
            <StatePill state="accepted" />
          </div>
          <p className="mt-1 text-[10px] text-slate">Current run · illustrative detailed capture</p>
          <Definition label="Journal" value="Complete · 80 events retained" />
          <Definition label="Artifacts" value="6 retained" />
          <Definition label="Payload redaction" value="Recorded per event" />
          <Definition label="Omissions" value="Recorded per event" />
          <Definition label="Usage coverage" value="9 of 9 responses" />
        </Card>
        <Card className="p-5">
          <div className="flex gap-3">
            <Info size={17} className="shrink-0 text-brand" />
            <div>
              <h3 className="text-xs font-semibold">Diagnostics are not project memory</h3>
              <p className="mt-2 text-[10px] leading-4 text-slate">
                Downloading or replaying a journal does not reconstruct save authority or trigger
                new agent execution.
              </p>
              <Link
                to={roadmapPath}
                className="mt-3 inline-block text-[10px] font-semibold text-brand"
              >
                Open project plan exports
              </Link>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
