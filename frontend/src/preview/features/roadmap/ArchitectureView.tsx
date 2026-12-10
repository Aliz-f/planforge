import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import { Link } from "react-router";
import {
ArchitectureAlternative,
ArchitectureDiagram,
PlanProvenance,
TechnologyStack
} from "./components/RoadmapComponents";


export function ArchitectureView({ projectId, runId }: { projectId: string; runId: string }) {
  const architecture = previewRoadmapPlan.architecture;
  return (
    <div className="space-y-5">
      <PlanProvenance provenance={previewRoadmapPlan.provenance} />
      <div className="grid gap-5 xl:grid-cols-[1.45fr_0.75fr]">
        <Card className="p-5">
          <h2 className="text-lg font-semibold">{architecture.pattern}</h2>
          <p className="mt-1 text-[10px] text-slate">
            Conceptual component map · recorded relationships, not measured runtime topology.
          </p>
          <div className="mt-4">
            <ArchitectureDiagram architecture={architecture} />
          </div>
        </Card>
        <Card className="p-5">
          <h2 className="text-lg font-semibold">Why this architecture?</h2>
          <p className="mt-1 text-[10px] text-slate">Selected design rationale</p>
          <span className="mt-3 inline-flex rounded bg-teal-soft px-3 py-1 text-[9px] font-semibold text-teal">
            Selected
          </span>
          <p className="mt-3 text-[10px] leading-4">{architecture.rationale}</p>
          <div className="mt-4 border-t border-line pt-3">
            <h3 className="text-[11px] font-semibold">Tradeoffs</h3>
            <ul className="mt-2 text-[10px] leading-4 text-slate">
              {architecture.tradeoffs.map((tradeoff) => (
                <li key={tradeoff}>• {tradeoff}</li>
              ))}
            </ul>
          </div>
          <div className="mt-4 rounded-lg bg-teal-soft p-3 text-[10px] text-slate">
            <strong className="block text-teal">Source evidence</strong>Citations{" "}
            {architecture.citationIds.join(", ")} establish provenance, not correctness.
          </div>
          <Link
            to={`/projects/${projectId}/runs/${runId}/execution/tools`}
            className="mt-4 flex justify-center rounded-lg border border-line p-2.5 text-[10px] font-semibold"
          >
            Open retrieval evidence
          </Link>
        </Card>
      </div>
      <Card className="p-5">
        <h2 className="text-lg font-semibold">Technology stack</h2>
        <div className="mt-3">
          <TechnologyStack technologies={architecture.technologies} />
        </div>
      </Card>
      <Card className="p-5">
        <h2 className="text-lg font-semibold">Alternatives & decisions</h2>
        <p className="mt-1 text-[10px] text-slate">
          Alternatives remain alternatives; they are not accepted decisions.
        </p>
        <div className="mt-4 space-y-2">
          {architecture.alternatives.map((alternative) => (
            <ArchitectureAlternative key={alternative.id} alternative={alternative} />
          ))}
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <div className="rounded-lg bg-teal-soft p-4 text-[10px]">
            <strong className="text-teal">Decisions</strong>
            <ul className="mt-2 space-y-1">
              {architecture.decisions.map((decision) => (
                <li key={decision}>• {decision}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-lg bg-canvas p-4 text-[10px] text-slate">
            <strong className="text-ink">Assumptions</strong>
            <ul className="mt-2 space-y-1">
              {architecture.assumptions.map((assumption) => (
                <li key={assumption}>• {assumption}</li>
              ))}
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
}
