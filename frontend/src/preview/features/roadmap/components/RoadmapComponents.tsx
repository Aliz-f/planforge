import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  ArrowRight,
  Check,
  Download,
  ExternalLink,
  FileJson,
  FileSpreadsheet,
  FileText,
  GitCompareArrows,
  LockKeyhole,
} from "lucide-react";
import type { ReactNode } from "react";
import { Link, NavLink } from "react-router";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import type {
  ArchitectureAlternativeRecord,
  ArchitectureRecord,
  CriticReviewRecord,
  PlanExportRequest,
  PlanProvenanceRecord,
  ProjectRevisionSummary,
  RevisionDifference,
  RiskRecord,
  RoadmapPlan,
  RoadmapRequirement,
  RoadmapTask,
  SaveOperationState,
  ValidationRecord,
} from "@/preview/types/roadmap";

const roadmapTabs = [
  { id: "overview", label: "Roadmap" },
  { id: "tasks", label: "Tasks" },
  { id: "requirements", label: "Requirements" },
  { id: "architecture", label: "Architecture" },
  { id: "review", label: "Risks & review" },
  { id: "save", label: "Save & export" },
];

export function RoadmapLayout({
  projectId,
  runId,
  activeView,
  title = "Project Roadmap",
  description,
  children,
}: {
  projectId: string;
  runId: string;
  activeView: string;
  title?: string;
  description: string;
  children: ReactNode;
}) {
  const executionBase = `/projects/${encodeURIComponent(projectId)}/runs/${encodeURIComponent(runId)}/execution`;
  const roadmapBase = `/projects/${encodeURIComponent(projectId)}/runs/${encodeURIComponent(runId)}/roadmap`;
  return (
    <div className="min-h-dvh">
      <header className="border-b border-line bg-white px-5 py-5 lg:px-8">
        <div className="mx-auto max-w-[1180px]">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
            <div>
              <div className="text-[10px] font-medium text-slate">
                Projects &nbsp;/&nbsp; Task Manager API &nbsp;/&nbsp; Run #{runId}
              </div>
              <h1 className="mt-3 text-[24px] font-bold tracking-[-0.035em]">{title}</h1>
              <p className="mt-1 text-xs text-slate">{description}</p>
            </div>
            <div className="flex items-center gap-3 text-[10px]">
              <span className="rounded-md bg-[#e8f7ef] px-5 py-1.5 font-semibold text-[#167548]">
                Completed
              </span>
              <span className="font-semibold text-slate">Design sample</span>
            </div>
          </div>
          <div className="mt-5 grid gap-1 rounded-[10px] bg-[#e7ebf3] p-1 md:grid-cols-2">
            <Link
              to={`${executionBase}/overview`}
              className="flex items-center gap-3 rounded-lg px-3 py-2 text-[11px] text-slate hover:bg-white/70"
            >
              <strong className="text-brand">01</strong>
              <span className="text-xs font-semibold">Execution Studio</span>
              <span className="hidden lg:inline">How the plan was produced</span>
            </Link>
            <Link
              to={`${roadmapBase}/overview`}
              className="flex items-center gap-3 rounded-lg bg-white px-3 py-2 text-[11px] text-slate"
            >
              <strong className="text-teal">02</strong>
              <span className="text-xs font-semibold text-teal">Project Roadmap</span>
              <span className="hidden lg:inline">What to build next</span>
            </Link>
          </div>
          {activeView !== "compare" && (
            <nav className="mt-3 flex gap-1 overflow-x-auto" aria-label="Roadmap sections">
              {roadmapTabs.map((tab) => (
                <NavLink
                  key={tab.id}
                  to={`${roadmapBase}/${tab.id}`}
                  className={() =>
                    `shrink-0 rounded-lg px-3 py-2 text-[11px] font-medium ${activeView === tab.id ? "bg-teal-soft font-semibold text-teal" : "text-slate hover:bg-canvas"}`
                  }
                >
                  {tab.label}
                </NavLink>
              ))}
            </nav>
          )}
        </div>
      </header>
      <section className="mx-auto max-w-[1180px] p-5 lg:p-8">{children}</section>
    </div>
  );
}

export function PlanSummary({ plan }: { plan: RoadmapPlan }) {
  const mandatory = plan.requirements.filter((item) => item.priority === "mandatory");
  const mappedMandatory = mandatory.filter((item) => item.taskIds.length);
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <SummaryMetric
        label="Estimated effort"
        value={`${plan.estimatedEffortHours} h`}
        note={`${plan.capacityHours} h available`}
      />
      <SummaryMetric
        label="Capacity reserve"
        value={`${plan.capacityHours - plan.estimatedEffortHours} h`}
        note={`${(((plan.capacityHours - plan.estimatedEffortHours) / plan.capacityHours) * 100).toFixed(1)}% remaining`}
      />
      <SummaryMetric
        label="Mandatory coverage"
        value={`${mappedMandatory.length} / ${mandatory.length}`}
        note="Mapped to planned tasks"
      />
      <SummaryMetric
        label="Ideal critical path"
        value={`${plan.idealParallelHours} h`}
        note="Unlimited parallel resources"
      />
    </div>
  );
}

function SummaryMetric({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <Card className="p-4">
      <div className="text-[10px] font-medium text-slate">{label}</div>
      <div className="mt-1 text-[22px] font-bold">{value}</div>
      <div className="mt-1 text-[10px] text-[#8390a3]">{note}</div>
    </Card>
  );
}

export function PlanProvenance({ provenance }: { provenance: PlanProvenanceRecord }) {
  const label =
    provenance.kind === "live_result"
      ? "LIVE ACCEPTED CANDIDATE · not saved"
      : provenance.kind === "recorded_result"
        ? "RECORDED PLANNING RESULT · read-only"
        : `SAVED PROJECT REVISION ${provenance.revision} · immutable`;
  return (
    <div
      className={`rounded-lg p-3 text-[10px] leading-4 ${provenance.kind === "live_result" ? "bg-teal-soft text-teal" : "border border-line bg-white text-slate"}`}
    >
      <strong className="block">{label}</strong>
      <span>
        {provenance.kind === "live_result"
          ? `Exact candidate ${provenance.candidateId}; saving requires explicit backend eligibility and consent.`
          : provenance.kind === "recorded_result"
            ? "Reconstructed from retained execution artifacts. This result never grants save authorization."
            : `Revision ${provenance.revision} is an immutable project snapshot associated with run #${provenance.runId}.`}
      </span>
    </div>
  );
}

export function CriticalPathIndicator({ task }: { task: RoadmapTask }) {
  return (
    <span
      className={`rounded px-2 py-1 text-[9px] font-semibold ${task.critical ? "bg-[#fff3dc] text-[#a96815]" : "bg-teal-soft text-teal"}`}
    >
      {task.critical ? "Critical path" : "Parallel work"}
    </span>
  );
}

export function GanttChart({
  tasks,
  selectedId,
  onSelect,
}: {
  tasks: RoadmapTask[];
  selectedId?: string;
  onSelect: (task: RoadmapTask) => void;
}) {
  const maxHour = Math.max(...tasks.map((task) => task.scheduledFinishHour), 1);
  return (
    <div>
      <div className="overflow-x-auto rounded-lg">
        <div className="min-w-[680px]">
          <div className="grid grid-cols-[190px_1fr] text-[9px] text-slate">
            <span />
            <div className="flex justify-between px-1">
              {Array.from({ length: 6 }, (_, index) => maxHour * index / 5).map((hour) => (
                <span key={hour}>{Number(hour.toFixed(2))}h</span>
              ))}
            </div>
          </div>
          <div className="mt-2 space-y-2">
            {tasks.map((task) => (
              <button
                key={task.id}
                type="button"
                onClick={() => onSelect(task)}
                className={`grid w-full grid-cols-[190px_1fr] items-center rounded-md p-1 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-focus ${selectedId === task.id ? "bg-brand-soft/60" : "hover:bg-canvas"}`}
              >
                <span className="truncate pr-3 text-[10px] font-medium">
                  {task.id} &nbsp;{task.title}
                </span>
                <span className="relative h-7 rounded bg-[linear-gradient(to_right,#e7ebf1_1px,transparent_1px)] bg-[size:20%_100%]">
                  <span
                    className={`absolute top-1 flex h-5 items-center rounded px-1.5 text-[9px] font-semibold text-white ${task.critical ? "bg-[#d18b31]" : "bg-[#329b93]"}`}
                    style={{
                      left: `${(task.scheduledStartHour / maxHour) * 100}%`,
                      width: `${((task.scheduledFinishHour - task.scheduledStartHour) / maxHour) * 100}%`,
                    }}
                  >
                    {task.effortHours}h
                  </span>
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>
      <div className="mt-4 flex gap-4 text-[9px] text-slate">
        <span>
          <i className="mr-1.5 inline-block h-2.5 w-2.5 rounded-sm bg-[#d18b31]" />
          Critical path
        </span>
        <span>
          <i className="mr-1.5 inline-block h-2.5 w-2.5 rounded-sm bg-[#329b93]" />
          Other planned work
        </span>
      </div>
      <details className="mt-4 text-[10px] text-slate">
        <summary className="cursor-pointer font-semibold text-ink">
          Accessible schedule table
        </summary>
        <table className="mt-2 w-full">
          <thead>
            <tr className="bg-table-head text-left">
              <th className="p-2">Task</th>
              <th>Start</th>
              <th>Finish</th>
              <th>Duration</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={task.id} className="border-t border-line">
                <td className="p-2">
                  {task.id} · {task.title}
                </td>
                <td>{task.scheduledStartHour} h</td>
                <td>{task.scheduledFinishHour} h</td>
                <td>{task.effortHours} h</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}

export function TaskCard({
  task,
  selected,
  onSelect,
}: {
  task: RoadmapTask;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full rounded-lg border p-3 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-focus ${selected ? "border-teal bg-teal-soft" : "border-line bg-white hover:bg-canvas"}`}
    >
      <div className="flex items-center gap-2">
        <span className="rounded bg-teal-soft px-2 py-1 text-[9px] font-semibold text-teal">
          {task.id}
        </span>
        <span className="rounded bg-canvas px-2 py-1 text-[9px] capitalize text-slate">
          {task.priority}
        </span>
        {task.critical && (
          <span className="ml-auto h-2 w-2 rounded-full bg-[#d18b31]" title="Critical path" />
        )}
      </div>
      <div className="mt-2 text-[11px] font-semibold">{task.title}</div>
      <div className="mt-1 text-[9px] text-slate">
        {task.effortHours} h ·{" "}
        {task.dependencyIds.length ? `After ${task.dependencyIds.join(", ")}` : "No dependencies"}
      </div>
    </button>
  );
}

export function TaskDetail({ task, tasks }: { task: RoadmapTask; tasks: RoadmapTask[] }) {
  const unlocks = tasks.filter((item) => item.dependencyIds.includes(task.id));
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <span className="rounded bg-teal-soft px-2 py-1 text-[9px] font-semibold text-teal">
          {task.id} · {task.priority}
        </span>
        <CriticalPathIndicator task={task} />
      </div>
      <h2 className="mt-3 text-lg font-semibold">{task.title}</h2>
      <p className="mt-1 text-[10px] text-slate">
        Selected work package · {task.effortHours} hours
      </p>
      <Detail label="Description" value={task.description} />
      <Detail
        label="Dependencies"
        value={
          task.dependencyIds.length
            ? task.dependencyIds.join(", ")
            : "None. This is the first planned task."
        }
      />
      <Detail
        label="Mapped requirements"
        value={task.requirementIds.join(", ") || "None recorded"}
      />
      <div className="mt-4 border-t border-line pt-3">
        <div className="text-[10px] font-semibold">Acceptance criteria</div>
        <ul className="mt-2 space-y-2 text-[10px] leading-4 text-slate">
          {task.acceptanceCriteria.map((criterion) => (
            <li key={criterion}>• {criterion}</li>
          ))}
        </ul>
      </div>
      <Detail
        label="Unlocks"
        value={
          unlocks.map((item) => `${item.id} ${item.title}`).join(" · ") || "No downstream task"
        }
      />
      <div className="mt-4 rounded-lg bg-teal-soft p-3 text-[10px] leading-4 text-slate">
        <strong className="block text-teal">Estimate, not status</strong>This plan does not
        represent actual task completion.
      </div>
    </Card>
  );
}

interface FlowData extends Record<string, unknown> {
  id: string;
  title: string;
  note: string;
  tone?: "teal" | "brand";
}
function FlowNode({ data }: NodeProps<Node<FlowData>>) {
  return (
    <div
      className={`w-40 rounded-lg border p-3 shadow-sm ${data.tone === "brand" ? "border-brand/30 bg-brand-soft" : "border-teal/30 bg-teal-soft"}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-slate" />
      <div className="text-[9px] font-semibold text-slate">{data.id}</div>
      <div className="mt-1 text-[11px] font-semibold">{data.title}</div>
      <div className="mt-1 text-[9px] text-slate">{data.note}</div>
      <Handle type="source" position={Position.Right} className="!bg-slate" />
    </div>
  );
}
const flowNodeTypes = { roadmap: FlowNode };

export function DependencyGraph({ tasks }: { tasks: RoadmapTask[] }) {
  const rowsByGroup = new Map<number, number>();
  const nodes: Node<FlowData>[] = tasks.map((task) => {
    const row = rowsByGroup.get(task.parallelGroup) ?? 0;
    rowsByGroup.set(task.parallelGroup, row + 1);
    return {
    id: task.id,
    type: "roadmap",
    position: { x: (task.parallelGroup - 1) * 210, y: row * 115 },
    data: {
      id: task.id,
      title: task.title,
      note: `${task.effortHours} h`,
      tone: task.critical ? "brand" : "teal",
    },
  }; });
  const edges: Edge[] = tasks.flatMap((task) =>
    task.dependencyIds.map((dependency) => ({
      id: `${dependency}-${task.id}`,
      source: dependency,
      target: task.id,
      style: { stroke: "#7f8da2" },
    })),
  );
  return (
    <div className="h-[430px] rounded-xl border border-line bg-white">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={flowNodeTypes}
        fitView
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#dfe5ed" gap={18} />
        <Controls showInteractive={false} />
      </ReactFlow>
      <span className="sr-only">
        Dependency graph.{" "}
        {tasks
          .map((task) => `${task.id} depends on ${task.dependencyIds.join(", ") || "nothing"}.`)
          .join(" ")}
      </span>
    </div>
  );
}

export function RequirementTable({
  requirements,
  selectedId,
  onSelect,
}: {
  requirements: RoadmapRequirement[];
  selectedId: string;
  onSelect: (requirement: RoadmapRequirement) => void;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-white">
      {requirements.map((requirement) => (
        <button
          key={requirement.id}
          type="button"
          onClick={() => onSelect(requirement)}
          className={`grid w-full grid-cols-[60px_1fr_100px_110px] gap-3 border-t border-line p-3 text-left text-[10px] first:border-0 ${selectedId === requirement.id ? "bg-teal-soft" : "hover:bg-canvas"}`}
        >
          <strong>{requirement.id}</strong>
          <span>{requirement.title}</span>
          <span className="capitalize text-slate">{requirement.priority}</span>
          <span className="text-slate">
            {requirement.deferred ? "Deferred" : `${requirement.taskIds.length} tasks`}
          </span>
        </button>
      ))}
    </div>
  );
}

export function TraceabilityMatrix({
  requirements,
  tasks,
  onSelect,
}: {
  requirements: RoadmapRequirement[];
  tasks: RoadmapTask[];
  onSelect: (requirement: RoadmapRequirement) => void;
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[610px] border-separate border-spacing-2 text-[10px]">
        <thead>
          <tr>
            <th className="text-left text-slate">Requirement → task</th>
            {tasks.map((task) => (
              <th key={task.id} className="text-slate">
                {task.id}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {requirements.map((requirement) => (
            <tr key={requirement.id}>
              <th className="pr-4 text-left font-medium">
                <button onClick={() => onSelect(requirement)} className="hover:text-teal">
                  {requirement.id} · {requirement.title}
                </button>
              </th>
              {tasks.map((task) => {
                const mapped = requirement.taskIds.includes(task.id);
                return (
                  <td
                    key={task.id}
                    className={`h-8 w-12 rounded text-center font-bold ${mapped ? "bg-teal text-white" : "bg-canvas text-transparent"}`}
                    aria-label={`${requirement.id} ${mapped ? "maps to" : "does not map to"} ${task.id}`}
                  >
                    {mapped ? <Check size={13} className="mx-auto" /> : "—"}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ArchitectureDiagram({ architecture }: { architecture: ArchitectureRecord }) {
  const nodes: Node<FlowData>[] = architecture.components.map((component, index) => ({
    id: component.id,
    type: "roadmap",
    position: { x: (index % 3) * 220, y: Math.floor(index / 3) * 120 },
    data: {
      id: component.id,
      title: component.name,
      note: component.responsibility,
      tone: component.kind === "technology" ? "brand" : "teal",
    },
  }));
  const edges: Edge[] = architecture.relationships.map((relationship, index) => ({
    id: `arch-${index}`,
    source: relationship.source,
    target: relationship.target,
    label: relationship.label,
    style: { stroke: "#7f8da2" },
    labelStyle: { fontSize: 9 },
  }));
  return (
    <div className="h-[330px] rounded-lg border border-line bg-canvas">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={flowNodeTypes}
        fitView
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#dfe5ed" gap={18} />
      </ReactFlow>
      <span className="sr-only">
        {architecture.components
          .map((component) => `${component.id} ${component.name}: ${component.responsibility}.`)
          .join(" ")}
      </span>
    </div>
  );
}

export function ArchitectureAlternative({
  alternative,
}: {
  alternative: ArchitectureAlternativeRecord;
}) {
  return (
    <div className="grid gap-2 rounded-lg border border-line p-3 text-[10px] md:grid-cols-4">
      <strong>{alternative.name}</strong>
      <span>{alternative.advantage}</span>
      <span className="text-slate">{alternative.tradeoff}</span>
      <span className="text-slate">{alternative.reasonNotSelected}</span>
    </div>
  );
}

export function TechnologyStack({ technologies }: { technologies: string[] }) {
  return (
    <div className="flex flex-wrap gap-2">
      {technologies.map((technology) => (
        <span
          key={technology}
          className="rounded-md bg-brand-soft px-3 py-1.5 text-[10px] font-semibold text-brand"
        >
          {technology}
        </span>
      ))}
    </div>
  );
}

export function RiskMatrix({ risks }: { risks: RiskRecord[] }) {
  const levels = ["high", "medium", "low"] as const;
  return (
    <div>
      <div className="grid grid-cols-[70px_repeat(3,1fr)] gap-2 text-center text-[10px]">
        <span className="text-left text-slate">Likelihood</span>
        {levels
          .slice()
          .reverse()
          .map((level) => (
            <span key={level} className="text-slate capitalize">
              {level}
            </span>
          ))}
        {levels.map((likelihood) => (
          <div key={likelihood} className="contents">
            <span className="self-center text-left capitalize text-slate">{likelihood}</span>
            {levels
              .slice()
              .reverse()
              .map((impact) => {
                const count = risks.filter(
                  (risk) => risk.likelihood === likelihood && risk.impact === impact,
                ).length;
                const tone = count
                  ? impact === "high"
                    ? "bg-[#f5cf94] text-[#a96815]"
                    : "bg-[#fbe9c7] text-[#a96815]"
                  : "bg-table-head text-[#8390a3]";
                return (
                  <div
                    key={impact}
                    className={`grid h-14 place-items-center rounded-md text-base font-bold ${tone}`}
                  >
                    {count}
                  </div>
                );
              })}
          </div>
        ))}
      </div>
      <p className="mt-4 text-[9px] text-slate">
        Counts only. Color is supplementary; numeric values are primary.
      </p>
    </div>
  );
}

export function RiskRegister({ risks }: { risks: RiskRecord[] }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-line">
      <table className="w-full min-w-[720px] text-left text-[10px]">
        <thead className="bg-table-head text-slate">
          <tr>
            <th className="p-3">Risk</th>
            <th>Category</th>
            <th>Likelihood</th>
            <th>Impact</th>
            <th>References</th>
            <th>Mitigation</th>
          </tr>
        </thead>
        <tbody>
          {risks.map((risk) => (
            <tr key={risk.id} className="border-t border-line">
              <td className="p-3 font-medium">{risk.description}</td>
              <td>{risk.category}</td>
              <td className="capitalize">{risk.likelihood}</td>
              <td className="capitalize">{risk.impact}</td>
              <td>
                {[...risk.relatedRequirementIds, ...risk.relatedTaskIds].join(", ") || "None"}
              </td>
              <td className="pr-3">{risk.mitigation}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ValidationSummary({ validations }: { validations: ValidationRecord[] }) {
  return (
    <Card className="p-5">
      <h3 className="text-sm font-semibold">Validation summary</h3>
      <div className="mt-3 space-y-2">
        {validations.map((validation) => (
          <div key={validation.id} className="flex gap-3 rounded-lg bg-canvas p-3 text-[10px]">
            <span
              className={`h-fit rounded px-2 py-1 font-semibold ${validation.status === "passed" ? "bg-teal-soft text-teal" : "bg-[#fff3dc] text-[#a96815]"}`}
            >
              {validation.category}
            </span>
            <span className="text-slate">
              {validation.finding}
              {validation.eventId && ` · ${validation.eventId}`}
            </span>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function CriticReview({
  review,
  evidencePath,
}: {
  review: CriticReviewRecord;
  evidencePath: string;
}) {
  const status = review.requested ? review.status.replace("_", " ") : "not requested";
  return (
    <Card className="p-5">
      <div className="flex items-center gap-3">
        <h3 className="text-lg font-semibold">Independent review</h3>
        <span className="rounded bg-[#e8f7ef] px-4 py-1 text-[9px] font-semibold capitalize text-[#167548]">
          {status}
        </span>
      </div>
      <p className="mt-2 text-[10px] text-slate">
        {review.reviewedCandidateId
          ? `${review.reviewedCandidateId} · exact reviewed candidate`
          : "No reviewed candidate reference"}
      </p>
      <Detail label="Verdict" value={review.verdict ?? "Unavailable"} />
      <Detail
        label="Feedback"
        value={
          review.feedback ??
          (review.requested ? "Unavailable or incomplete" : "Critic review was not requested.")
        }
      />
      <Detail label="Event references" value={review.eventIds.join(", ") || "None recorded"} />
      <Link
        to={evidencePath}
        className="mt-4 flex items-center justify-center gap-2 rounded-lg border border-line p-2.5 text-[10px] font-semibold hover:bg-canvas"
      >
        See exact Critic evidence <ExternalLink size={12} />
      </Link>
      <p className="mt-3 text-[9px] text-slate">
        Approval applies only to the exact reviewed candidate and is not an implementation
        guarantee.
      </p>
    </Card>
  );
}

export function SaveConsentPanel({
  plan,
  consent,
  onConsent,
  operationState,
  onSave,
}: {
  plan: RoadmapPlan;
  consent: boolean;
  onConsent: (checked: boolean) => void;
  operationState: SaveOperationState;
  onSave: () => void;
}) {
  const eligible =
    plan.provenance.kind === "live_result" &&
    plan.provenance.saveEligible &&
    plan.provenance.accepted &&
    !plan.provenance.readOnly;
  const stateMessage: Record<SaveOperationState, string> = {
    idle: "No save operation started.",
    pending: "Save pending. Do not retry automatically.",
    committed: "Committed by backend receipt.",
    rejected: "Save rejected by the backend.",
    cancelled: "Save operation cancelled.",
    conflict: "Revision conflict. Inspect the current project revision.",
    error: "Save failed. Inspect operation state before retrying.",
    unknown_outcome: "Outcome unknown. A timeout does not mean the save did not happen.",
  };
  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">Save project revision</h2>
      <p className="mt-1 text-[10px] text-slate">
        {plan.provenance.projectName} · current revision{" "}
        {plan.provenance.baseRevision ?? plan.provenance.revision}
      </p>
      <span
        className={`mt-3 inline-flex rounded px-3 py-1 text-[9px] font-semibold ${eligible ? "bg-teal-soft text-teal" : "bg-table-head text-slate"}`}
      >
        {eligible ? "Eligible live result" : "Not eligible to save"}
      </span>
      <Detail label="Exact candidate" value={plan.provenance.candidateId ?? "Unavailable"} />
      <div className="mt-3 space-y-2 text-[10px] text-slate">
        <p>
          • {plan.requirements.length} requirements · {plan.tasks.length} tasks ·{" "}
          {plan.estimatedEffortHours} h estimated
        </p>
        <p>• Architecture, assumptions, decisions and deferred requirements</p>
        <p>• Accepted run association and citation records</p>
      </div>
      <label className="mt-4 flex cursor-pointer items-start gap-3 rounded-lg border border-line bg-canvas p-3 text-[10px] font-medium">
        <input
          type="checkbox"
          checked={consent}
          disabled={!eligible}
          onChange={(event) => onConsent(event.target.checked)}
          className="mt-0.5 h-4 w-4 accent-teal"
        />
        I have reviewed this exact candidate and authorize creating a new project revision.
      </label>
      <Button
        variant="teal"
        disabled={!eligible || !consent || operationState === "pending"}
        onClick={onSave}
        className="mt-3 w-full"
      >
        {operationState === "pending" ? "Save pending" : "Save revision"}
      </Button>
      <p className="mt-2 text-[9px] text-slate">
        Preview backend actions are unavailable. Expected revision is checked again on save.
      </p>
      {operationState !== "idle" && (
        <div className="mt-3 rounded-lg bg-[#fff3dc] p-3 text-[10px] text-[#805113]">
          {stateMessage[operationState]}
        </div>
      )}
      <div className="mt-4 rounded-lg bg-[#fff3dc] p-3 text-[10px] leading-4 text-slate">
        <strong className="block text-[#a96815]">Conflict and replay protection</strong>Never
        auto-replay a write. Unknown outcomes require inspection of the actual project and
        operation.
      </div>
    </Card>
  );
}

export function PlanExportPanel({
  onExport,
  executionExportPath,
}: {
  onExport: (request: PlanExportRequest) => void;
  executionExportPath: string;
}) {
  const formats = [
    {
      format: "markdown" as const,
      title: "Development roadmap",
      label: "Markdown",
      description: "Readable requirements, architecture and tasks",
      icon: FileText,
    },
    {
      format: "json" as const,
      title: "Structured plan",
      label: "JSON",
      description: "Complete structured accepted result",
      icon: FileJson,
    },
    {
      format: "csv" as const,
      title: "Work packages",
      label: "CSV",
      description: "Task IDs, estimates, dependencies and acceptance criteria",
      icon: FileSpreadsheet,
    },
  ];
  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">Export the usable plan</h2>
      <p className="mt-1 text-[10px] text-slate">Separate from diagnostic execution evidence</p>
      <div className="mt-4 space-y-3">
        {formats.map((item) => (
          <div key={item.format} className="rounded-lg border border-line bg-canvas p-4">
            <div className="flex items-center gap-2">
              <item.icon size={16} className="text-teal" />
              <strong className="text-xs">{item.title}</strong>
              <span className="rounded bg-teal-soft px-2 py-1 text-[9px] font-semibold text-teal">
                {item.label}
              </span>
            </div>
            <p className="mt-2 text-[10px] text-slate">{item.description}</p>
            <Button
              variant="teal"
              disabled
              onClick={() =>
                onExport({
                  projectId: "task-manager-api",
                  source: { kind: "live_result", runId: "042", candidateId: "candidate-b" },
                  format: item.format,
                })
              }
              className="mt-3"
            >
              <Download size={12} />
              Backend unavailable
            </Button>
          </div>
        ))}
      </div>
      <Link
        to={executionExportPath}
        className="mt-4 inline-flex items-center gap-2 text-[10px] font-semibold text-brand"
      >
        Open execution journal exports <ExternalLink size={12} />
      </Link>
      <div className="mt-4 flex gap-2 rounded-lg bg-[#fff3dc] p-3 text-[9px] leading-4 text-slate">
        <LockKeyhole size={13} className="shrink-0" />
        Exports may contain private requirements and architecture. CSV integration must neutralize
        spreadsheet formulas. Export never grants save authorization or starts planning.
      </div>
    </Card>
  );
}

export function RevisionSelector({
  label,
  revisions,
  value,
  onChange,
  exclude,
}: {
  label: string;
  revisions: ProjectRevisionSummary[];
  value: number;
  onChange: (revision: number) => void;
  exclude?: number;
}) {
  return (
    <label className="block rounded-xl border border-line bg-white p-4">
      <span className="text-[10px] font-semibold text-slate">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="mt-2 w-full bg-transparent text-sm font-semibold outline-none"
      >
        {revisions
          .filter((revision) => revision.revision !== exclude)
          .map((revision) => (
            <option key={revision.revision} value={revision.revision}>
              Revision {revision.revision} · {revision.effortHours} h · {revision.taskCount} tasks
              {revision.current ? " · current" : ""}
            </option>
          ))}
      </select>
    </label>
  );
}

export function RevisionComparison({ differences }: { differences: RevisionDifference[] }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-line">
      <table className="w-full min-w-[650px] text-left text-[10px]">
        <thead className="bg-table-head text-slate">
          <tr>
            <th className="p-3">Stable field</th>
            <th>Before</th>
            <th>After</th>
            <th>Change</th>
          </tr>
        </thead>
        <tbody>
          {differences.map((difference) => (
            <tr key={difference.stableId} className="border-t border-line">
              <td className="p-3 font-medium">{difference.field}</td>
              <td>{difference.before ?? "Not recorded"}</td>
              <td>{difference.after ?? "Removed"}</td>
              <td className="capitalize">{difference.change}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function RevisionHistory({
  revisions,
  comparePath,
}: {
  revisions: ProjectRevisionSummary[];
  comparePath: string;
}) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Revision history</h3>
        <Link
          to={comparePath}
          className="inline-flex items-center gap-2 text-[10px] font-semibold text-brand"
        >
          <GitCompareArrows size={13} />
          Compare revisions
        </Link>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        {revisions.map((revision, index) => (
          <div key={revision.revision} className="contents">
            {index > 0 && <ArrowRight size={13} className="text-slate" />}
            <span
              className={`rounded px-4 py-1.5 text-[9px] font-semibold ${revision.current ? "bg-brand-soft text-brand" : "bg-canvas text-slate"}`}
            >
              Revision {revision.revision}
              {revision.current ? " · current" : ""}
            </span>
          </div>
        ))}
      </div>
    </Card>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="mt-4 border-t border-line pt-3">
      <div className="text-[10px] font-semibold">{label}</div>
      <p className="mt-1 text-[10px] leading-4 text-slate">{value}</p>
    </div>
  );
}
