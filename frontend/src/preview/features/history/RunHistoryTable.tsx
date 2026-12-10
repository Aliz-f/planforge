import { Card } from "@/components/ui/Card";
import { Pagination } from "@/components/ui/Pagination";
import type { PlanningRun } from "@/preview/types/domain";
import { Link } from "react-router";

export function RunHistoryTable({ runs }: { runs: PlanningRun[] }) {
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-ink">Recent planning sessions</h2>
          <p className="mt-2 text-xs text-slate">
            Open the visual result or trace without a new provider call.
          </p>
        </div>
        <Pagination label="Execution history" />
      </div>
      <div className="mt-3 overflow-x-auto rounded-lg border border-line">
        <table className="w-full min-w-[760px] table-fixed text-left">
          <thead className="h-12 bg-table-head text-[10px] font-semibold text-slate">
            <tr>
              <th className="w-[10%] px-2">Run</th>
              <th className="w-[24%] px-2">Project</th>
              <th className="w-[14%] px-2">Outcome</th>
              <th className="w-[10%] px-2">Elapsed</th>
              <th className="w-[14%] px-2">Capture</th>
              <th className="px-2">Link</th>
            </tr>
          </thead>
          <tbody className="text-xs text-ink">
            {runs.map((run, index) => (
              <tr key={run.id} className={`h-12 ${index % 2 ? "bg-slate-50" : "bg-white"}`}>
                <td className="px-2">{run.id}</td>
                <td className="px-2">{run.projectName}</td>
                <td className="px-2">{run.outcome}</td>
                <td className="px-2">{run.elapsedSeconds.toFixed(1)} s</td>
                <td className="px-2">{run.captureMode}</td>
                <td className="px-2">
                  <Link
                    className="font-medium hover:text-brand hover:underline"
                    to={run.actionPath}
                  >
                    {run.actionLabel}
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-2.5 rounded-lg bg-brand-soft p-3 text-xs">
        <p className="font-semibold text-brand">Historical copies</p>
        <p className="mt-1 text-slate">
          Opening a retained run never reruns agents or grants permission to save.
        </p>
      </div>
    </Card>
  );
}
