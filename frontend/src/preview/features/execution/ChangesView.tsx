import { Card } from "@/components/ui/Card";
import {
previewCandidateChanges,
previewCandidates
} from "@/preview/mocks/executionPreviewData";
import {
ChevronRight
} from "lucide-react";
import {
CandidateComparison,
ReviewPanel,
StatePill
} from "./components/ExecutionComponents";


export function ChangesView({ roadmapPath }: { roadmapPath: string }) {
  return (
    <div className="space-y-5">
      <Card className="p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center">
          <div className="mr-auto">
            <h2 className="text-sm font-semibold">Candidate lineage</h2>
            <p className="mt-1 text-[10px] text-slate">
              References are linked by retained artifact and review evidence, not inferred from
              message text.
            </p>
          </div>
          {[
            "Candidate A · Draft · 32 h",
            "Candidate B · Validated · 31 h",
            "Critic · Approves exact B",
            "Final · Accepted B",
          ].map((step, index) => (
            <div key={step} className="flex items-center gap-3 text-[10px] font-semibold">
              <span
                className={`grid h-7 w-7 place-items-center rounded-full ${index === 0 ? "bg-table-head text-slate" : "bg-teal-soft text-teal"}`}
              >
                {index + 1}
              </span>
              <span>{step}</span>
              {index < 3 && <ChevronRight className="hidden text-slate lg:block" size={14} />}
            </div>
          ))}
        </div>
      </Card>
      <div className="grid gap-5 xl:grid-cols-[1.45fr_0.65fr]">
        <CandidateComparison
          before={previewCandidates[0]}
          after={previewCandidates[1]}
          changes={previewCandidateChanges}
        />
        <ReviewPanel roadmapPath={roadmapPath} />
      </div>
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3 text-[10px]">
          <StatePill state="accepted" />
          <strong>Publication status:</strong>
          <span className="text-slate">
            Candidate B is the accepted run result. It is not a persistent project revision until
            explicitly saved through the roadmap workflow.
          </span>
        </div>
      </Card>
    </div>
  );
}
