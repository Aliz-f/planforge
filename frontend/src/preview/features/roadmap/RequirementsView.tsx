import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import type {
RequirementPriority,
RoadmapRequirement
} from "@/preview/types/roadmap";
import { AlertTriangle } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import {
PlanProvenance,
RequirementTable,
TraceabilityMatrix
} from "./components/RoadmapComponents";
import { Metric } from "./RoadmapViewHelpers";

export function RequirementsView({ projectId, runId }: { projectId: string; runId: string }) {
  const plan = previewRoadmapPlan;
  const [selected, setSelected] = useState<RoadmapRequirement>(plan.requirements[3]);
  const [filter, setFilter] = useState<"all" | RequirementPriority | "deferred">("all");
  const visible = plan.requirements.filter(
    (requirement) =>
      filter === "all" ||
      (filter === "deferred" ? requirement.deferred : requirement.priority === filter),
  );
  const mandatory = plan.requirements.filter((item) => item.priority === "mandatory");
  return (
    <div className="space-y-5">
      <PlanProvenance provenance={plan.provenance} />
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Requirements" value="5" note="4 mandatory · 1 optional" />
        <Metric
          label="Mandatory mapped"
          value={`${mandatory.filter((item) => item.taskIds.length).length} / ${mandatory.length}`}
          note="Structural coverage"
        />
        <Metric label="Planned tasks" value="6" note="31 h total effort" />
        <Metric label="Deferred" value="1" note="Email notifications" />
      </div>
      <div className="flex flex-wrap gap-2">
        {["all", "mandatory", "recommended", "optional", "deferred"].map((item) => (
          <button
            key={item}
            onClick={() => setFilter(item as typeof filter)}
            className={`rounded-lg px-3 py-2 text-[10px] font-semibold capitalize ${filter === item ? "bg-teal text-white" : "border border-line bg-white"}`}
          >
            {item}
          </button>
        ))}
      </div>
      <div className="grid gap-5 xl:grid-cols-[1.5fr_0.75fr]">
        <Card className="p-5">
          <h2 className="text-lg font-semibold">Requirement → task coverage</h2>
          <p className="mt-1 text-[10px] text-slate">
            A filled cell means a planned task is mapped to that requirement.
          </p>
          <div className="mt-4">
            <TraceabilityMatrix requirements={visible} tasks={plan.tasks} onSelect={setSelected} />
          </div>
          <p className="mt-4 text-[9px] text-slate">
            Mapped coverage is not proof of implementation or test execution.
          </p>
        </Card>
        <Card className="p-5">
          <span className="rounded bg-teal-soft px-3 py-1 text-[9px] font-semibold text-teal">
            {selected.id} · {selected.priority}
          </span>
          <h2 className="mt-3 text-lg font-semibold">{selected.title}</h2>
          <p className="mt-2 text-[10px] leading-4 text-slate">{selected.description}</p>
          <section className="mt-4 border-t border-line pt-3">
            <h3 className="text-[10px] font-semibold">Planned coverage</h3>
            <p className="mt-1 text-[10px] text-slate">
              {selected.taskIds.length
                ? `Mapped to ${selected.taskIds.join(" and ")}`
                : "No task mapping recorded"}
            </p>
          </section>
          {selected.deferred ? (
            <div className="mt-4 rounded-lg bg-[#fff3dc] p-3 text-[10px] text-slate">
              <strong className="block text-[#a96815]">Deferred by scope optimization</strong>
              {selected.scopeReason}
            </div>
          ) : (
            <div className="mt-4 rounded-lg bg-teal-soft p-3 text-[10px] text-slate">
              <strong className="block text-teal">Coverage verified structurally</strong>Mapped
              tasks are present in the accepted plan.
            </div>
          )}
          <Link
            to={`/projects/${projectId}/runs/${runId}/roadmap/tasks`}
            className="mt-4 flex justify-center rounded-lg bg-teal p-2.5 text-[10px] font-semibold text-white"
          >
            Open task planner
          </Link>
        </Card>
      </div>
      <Card className="p-5">
        <h2 className="text-lg font-semibold">Requirements list</h2>
        <div className="mt-3">
          <RequirementTable
            requirements={visible}
            selectedId={selected.id}
            onSelect={setSelected}
          />
        </div>
        {plan.requirements.some(
          (requirement) => !requirement.deferred && !requirement.taskIds.length,
        ) && (
          <div className="mt-3 rounded-lg bg-[#fff3dc] p-3 text-[10px] text-[#805113]">
            <AlertTriangle size={13} className="mr-2 inline" />
            Uncovered planned requirements require backend review.
          </div>
        )}
      </Card>
      <Card className="p-5">
        <h2 className="text-sm font-semibold">Deferred requirements</h2>
        <p className="mt-1 text-[10px] text-slate">
          Explicit scope decisions; no silent removal of mandatory requirements.
        </p>
        <div className="mt-3">
          {plan.requirements
            .filter((item) => item.deferred)
            .map((item) => (
              <div
                key={item.id}
                className="grid gap-2 rounded-lg bg-canvas p-3 text-[10px] md:grid-cols-[60px_1fr_100px_2fr]"
              >
                <strong>{item.id}</strong>
                <span>{item.title}</span>
                <span className="capitalize">{item.priority}</span>
                <span className="text-slate">{item.scopeReason}</span>
              </div>
            ))}
        </div>
      </Card>
    </div>
  );
}
