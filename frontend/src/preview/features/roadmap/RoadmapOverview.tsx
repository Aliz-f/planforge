import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import { useState } from "react";
import { Link } from "react-router";
import {
GanttChart,
PlanProvenance,
PlanSummary,
TaskCard
} from "./components/RoadmapComponents";


export function RoadmapOverview({ projectId, runId }: { projectId: string; runId: string }) {
  const plan = previewRoadmapPlan;
  const [selected, setSelected] = useState(plan.tasks[0]);
  const base = `/projects/${projectId}/runs/${runId}/roadmap`;
  return (
    <div className="space-y-5">
      <PlanProvenance provenance={plan.provenance} />
      <PlanSummary plan={plan} />
      <div className="grid gap-5 xl:grid-cols-[1.55fr_0.75fr]">
        <Card className="p-5">
          <h2 className="text-lg font-semibold">Development schedule</h2>
          <p className="mt-1 text-[10px] text-slate">
            Relative hours · backend-provided schedule · estimated work, not calendar deadlines
          </p>
          <div className="mt-5">
            <GanttChart tasks={plan.tasks} selectedId={selected.id} onSelect={setSelected} />
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">Plan at a glance</h2>
              <p className="mt-1 text-[10px] text-slate">Revision 2 · accepted plan</p>
            </div>
            <span className="rounded bg-[#e8f7ef] px-3 py-1 text-[9px] font-semibold text-[#167548]">
              Critic approved
            </span>
          </div>
          <h3 className="mt-4 text-sm font-semibold">{plan.architecture.pattern}</h3>
          <p className="mt-1 text-[10px] text-slate">
            {plan.architecture.technologies.join(" · ")}
          </p>
          <div className="mt-4 border-t border-line pt-3">
            <span className="text-[10px] font-semibold text-teal">Selected task</span>
            <h3 className="mt-2 text-sm font-semibold">
              {selected.id} · {selected.title}
            </h3>
            <p className="mt-1 text-[10px] text-slate">
              {selected.effortHours} hours ·{" "}
              {selected.dependencyIds.length
                ? `after ${selected.dependencyIds.join(", ")}`
                : "no dependencies"}
            </p>
          </div>
          <div className="mt-4 rounded-lg bg-teal-soft p-3 text-[10px] text-slate">
            <strong className="block text-teal">Next dependency wave</strong>
            {plan.tasks
              .filter((task) => task.dependencyIds.includes(selected.id))
              .map((task) => `${task.id} ${task.title}`)
              .join(" and ") || "No direct downstream tasks"}{" "}
            can start after {selected.id}.
          </div>
          <Link
            to={`${base}/tasks`}
            className="mt-4 flex justify-center rounded-lg bg-teal p-2.5 text-[10px] font-semibold text-white"
          >
            Explore tasks
          </Link>
          <p className="mt-3 text-[9px] text-slate">
            Plan is proposed work; not implementation progress.
          </p>
        </Card>
      </div>
      <Card className="p-5">
        <h2 className="text-sm font-semibold">Your next work packages</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          {plan.tasks.slice(0, 3).map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              selected={selected.id === task.id}
              onSelect={() => setSelected(task)}
            />
          ))}
        </div>
      </Card>
    </div>
  );
}
