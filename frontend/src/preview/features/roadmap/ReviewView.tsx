import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import {
CriticReview,
PlanProvenance,
RiskMatrix,
RiskRegister,
ValidationSummary
} from "./components/RoadmapComponents";


export function ReviewView({ projectId, runId }: { projectId: string; runId: string }) {
  const plan = previewRoadmapPlan;
  return (
    <div className="space-y-5">
      <PlanProvenance provenance={plan.provenance} />
      <div className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]">
        <Card className="p-5">
          <h2 className="text-lg font-semibold">Risk register</h2>
          <p className="mt-1 text-[10px] text-slate">
            Advisory planning assessments, not independently verified incidents.
          </p>
          <div className="mt-4">
            <RiskMatrix risks={plan.risks} />
          </div>
        </Card>
        <CriticReview
          review={plan.criticReview}
          evidencePath={`/projects/${projectId}/runs/${runId}/execution/changes`}
        />
      </div>
      <ValidationSummary validations={plan.validations} />
      <Card className="p-5">
        <h2 className="text-lg font-semibold">Risk mitigation actions</h2>
        <p className="mt-1 text-[10px] text-slate">
          Recorded evidence, assumptions and preparation steps remain distinct.
        </p>
        <div className="mt-4">
          <RiskRegister risks={plan.risks} />
        </div>
        <details className="mt-4 text-[10px] text-slate">
          <summary className="cursor-pointer font-semibold text-ink">
            Evidence and assumptions
          </summary>
          {plan.risks.map((risk) => (
            <div key={risk.id} className="mt-2 rounded-lg bg-canvas p-3">
              <strong>
                {risk.id} · {risk.description}
              </strong>
              <p className="mt-1">{risk.evidence}</p>
              {risk.assumption && <p className="mt-1">Assumption: {risk.assumption}</p>}
            </div>
          ))}
        </details>
      </Card>
    </div>
  );
}
