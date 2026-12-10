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
  AlertTriangle,
  ArrowRight,
  CircleDot,
  Clock3,
  Download,
  ExternalLink,
  FileJson,
  Link2,
  LockKeyhole,
  MessageSquareText,
  ShieldCheck,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import type {
  AgentMessageRecord,
  CandidateChange,
  CandidateVersion,
  ClarificationAnswer,
  ExecutionBudgetRecord,
  ExecutionEvent,
  JournalExportRequest,
  KnowledgeSource,
  RunIdentity,
  RunState,
  ToolExecution,
} from "@/preview/types/execution";

const statusTone: Record<string, string> = {
  completed: "bg-teal-soft text-teal",
  running: "bg-[#e8f0ff] text-brand",
  queued: "bg-[#eef1f5] text-slate",
  waiting_for_clarification: "bg-[#fff3d9] text-[#9a6210]",
  cancellation_requested: "bg-[#fff0e7] text-[#ad4f1b]",
  failed: "bg-[#feecec] text-[#b83939]",
  cancelled: "bg-[#eef1f5] text-slate",
  timed_out: "bg-[#fff0e7] text-[#ad4f1b]",
  returned: "bg-teal-soft text-teal",
  accepted: "bg-teal-soft text-teal",
  approved: "bg-teal-soft text-teal",
  dispatched: "bg-brand-soft text-brand",
  started: "bg-brand-soft text-brand",
  redacted: "bg-[#feecec] text-[#b83939]",
  metadata_only: "bg-[#eef1f5] text-slate",
};

export function RunStatus({ state }: { state: RunState }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide ${statusTone[state]}`}
    >
      <CircleDot size={11} />
      {state.replace(/_/g, " ")}
    </span>
  );
}

export function CaptureModeIndicator({ mode }: { mode: RunIdentity["captureMode"] }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-line bg-white px-2.5 py-1 text-[10px] font-semibold text-slate">
      {mode === "detailed" ? <ShieldCheck size={12} /> : <LockKeyhole size={12} />}
      {mode === "detailed" ? "Detailed capture" : "Metadata only"}
    </span>
  );
}

export function MetricCard({
  label,
  value,
  note,
}: {
  label: string;
  value?: string;
  note: string;
}) {
  return (
    <Card className="min-h-[105px] p-4">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-slate">{label}</div>
      <div className="mt-2 text-[22px] font-semibold tracking-[-0.03em] text-ink">
        {value ?? "Unavailable"}
      </div>
      <div className="mt-1 text-[10px] text-slate">{note}</div>
    </Card>
  );
}

interface ExecutionNodeData extends Record<string, unknown> {
  eyebrow: string;
  label: string;
  state: string;
  tone?: "brand" | "teal" | "purple" | "amber";
}

export function ExecutionNode({ data }: NodeProps<Node<ExecutionNodeData>>) {
  const tone = {
    brand: "border-brand/35 bg-brand-soft",
    teal: "border-teal/35 bg-teal-soft",
    purple: "border-[#7d6ad4]/35 bg-[#f1edff]",
    amber: "border-[#d4972e]/35 bg-[#fff7e5]",
  }[data.tone ?? "brand"];
  return (
    <div className={`w-[158px] rounded-xl border p-3 shadow-sm ${tone}`}>
      <Handle type="target" position={Position.Left} className="!h-2 !w-2 !border-0 !bg-slate" />
      <div className="text-[9px] font-semibold uppercase tracking-wide text-slate">
        {data.eyebrow}
      </div>
      <div className="mt-1 text-xs font-semibold text-ink">{data.label}</div>
      <div className="mt-1 text-[9px] text-slate">{data.state}</div>
      <Handle type="source" position={Position.Right} className="!h-2 !w-2 !border-0 !bg-slate" />
    </div>
  );
}

const nodeTypes = { execution: ExecutionNode };

export function ExecutionGraph({ live = false }: { live?: boolean }) {
  const nodes = useMemo<Node<ExecutionNodeData>[]>(
    () => [
      {
        id: "supervisor",
        type: "execution",
        position: { x: 20, y: 105 },
        data: {
          eyebrow: "Supervisor",
          label: "Requirements Engineer",
          state: live ? "Active · coordinating" : "Coordinates final acceptance",
          tone: "brand",
        },
      },
      {
        id: "architect",
        type: "execution",
        position: { x: 250, y: 18 },
        data: { eyebrow: "Design", label: "Software Architect", state: "Returned", tone: "purple" },
      },
      {
        id: "planner",
        type: "execution",
        position: { x: 250, y: 105 },
        data: {
          eyebrow: "Plan",
          label: "Project Planner",
          state: live ? "Active · tool span open" : "Returned",
          tone: "teal",
        },
      },
      {
        id: "critic",
        type: "execution",
        position: { x: 250, y: 192 },
        data: {
          eyebrow: "Review",
          label: "Plan Critic",
          state: live ? "Not observed" : "Returned · approved B",
          tone: "amber",
        },
      },
      {
        id: "knowledge",
        type: "execution",
        position: { x: 475, y: 38 },
        data: {
          eyebrow: "Native tool",
          label: "search_knowledge",
          state: "Returned · 2 sources",
          tone: "purple",
        },
      },
      {
        id: "validate",
        type: "execution",
        position: { x: 475, y: 145 },
        data: {
          eyebrow: "Native tool",
          label: "check_candidate",
          state: live ? "Awaiting return" : "Returned · valid",
          tone: "teal",
        },
      },
    ],
    [live],
  );
  const edges: Edge[] = [
    {
      id: "s-a",
      source: "supervisor",
      target: "architect",
      animated: live,
      style: { stroke: "#8090a8" },
    },
    {
      id: "s-p",
      source: "supervisor",
      target: "planner",
      animated: live,
      style: { stroke: "#8090a8" },
    },
    {
      id: "s-c",
      source: "supervisor",
      target: "critic",
      style: { stroke: "#8090a8", strokeDasharray: live ? "5 5" : undefined },
    },
    { id: "a-k", source: "architect", target: "knowledge", style: { stroke: "#7d6ad4" } },
    {
      id: "p-v",
      source: "planner",
      target: "validate",
      animated: live,
      style: { stroke: "#087e76" },
    },
  ];
  return (
    <div className="h-[300px] overflow-hidden rounded-xl border border-line bg-[#fbfcfe]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        minZoom={0.5}
        maxZoom={1.35}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#dfe5ed" gap={18} size={1} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}

export function EventTimeline({
  events,
  selectedSequence,
  onSelect,
  compact = false,
}: {
  events: ExecutionEvent[];
  selectedSequence?: number;
  onSelect?: (event: ExecutionEvent) => void;
  compact?: boolean;
}) {
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-white">
      <div className="min-w-[560px]">
        <div className="grid grid-cols-[60px_70px_120px_1fr_90px] gap-2 bg-table-head px-4 py-2.5 text-[9px] font-semibold uppercase tracking-wide text-slate">
          <span>Seq</span>
          <span>Time</span>
          <span>Actor</span>
          <span>Recorded action</span>
          <span>State</span>
        </div>
        <div
          className={compact ? "max-h-[240px] overflow-y-auto" : "max-h-[430px] overflow-y-auto"}
        >
          {events.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate">
              No retained events match these filters.
            </div>
          ) : (
            events.map((event) =>
              onSelect ? (
                <button
                  type="button"
                  key={event.id}
                  onClick={() => onSelect(event)}
                  className={`grid w-full grid-cols-[60px_70px_120px_1fr_90px] gap-2 border-t border-line px-4 py-3 text-left text-[11px] transition-colors first:border-0 hover:bg-canvas ${selectedSequence === event.sequence ? "bg-brand-soft/70" : ""}`}
                >
                  <span className="font-semibold text-ink">
                    #{String(event.sequence).padStart(2, "0")}
                  </span>
                  <span className="text-slate">{event.elapsedSeconds.toFixed(1)}s</span>
                  <span className="truncate text-slate">{event.actor}</span>
                  <span className="truncate font-medium text-ink">{event.action}</span>
                  <span>
                    <StatePill state={event.state} />
                  </span>
                </button>
              ) : (
                <div
                  key={event.id}
                  className="grid w-full grid-cols-[60px_70px_120px_1fr_90px] gap-2 border-t border-line px-4 py-3 text-left text-[11px] first:border-0"
                >
                  <span className="font-semibold text-ink">
                    #{String(event.sequence).padStart(2, "0")}
                  </span>
                  <span className="text-slate">{event.elapsedSeconds.toFixed(1)}s</span>
                  <span className="truncate text-slate">{event.actor}</span>
                  <span className="truncate font-medium text-ink">{event.action}</span>
                  <span>
                    <StatePill state={event.state} />
                  </span>
                </div>
              ),
            )
          )}
        </div>
      </div>
    </div>
  );
}

export function EventInspector({ event }: { event?: ExecutionEvent }) {
  if (!event) {
    return (
      <Card className="grid min-h-[260px] place-items-center p-5 text-xs text-slate">
        Select an event to inspect retained evidence.
      </Card>
    );
  }
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-3">
        <div className="text-[10px] font-semibold uppercase tracking-wide text-slate">
          Event #{event.sequence}
        </div>
        <StatePill state={event.state} />
      </div>
      <h3 className="mt-3 text-base font-semibold">{event.action}</h3>
      <p className="mt-1 text-xs text-slate">
        {event.actor} · elapsed {event.elapsedSeconds.toFixed(1)} s
      </p>
      <Definition label="Category" value={event.category} />
      <Definition label="Parent span" value={event.parentSpanId ?? "No parent recorded"} />
      <Definition label="Span" value={event.spanId ?? "Unavailable"} />
      <Definition
        label="Related artifacts"
        value={event.artifactIds?.join(", ") ?? "None recorded"}
      />
      {event.detail && (
        <div className="mt-4 rounded-lg bg-teal-soft p-3 text-[11px] leading-5 text-teal-dark">
          {event.detail}
        </div>
      )}
      {event.omissionReason && (
        <div className="mt-4 rounded-lg bg-[#fff3d9] p-3 text-[11px] text-[#805113]">
          {event.omissionReason}
        </div>
      )}
    </Card>
  );
}

export function AgentMessage({
  message,
  selected,
  onClick,
}: {
  message: AgentMessageRecord;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full rounded-xl border p-4 text-left transition-colors ${selected ? "border-brand bg-brand-soft/60" : "border-line bg-white hover:bg-canvas"}`}
    >
      <div className="flex items-center justify-between gap-3 text-[10px] text-slate">
        <span className="font-semibold text-ink">
          {message.sender} {message.recipient ? `→ ${message.recipient}` : ""}
        </span>
        <span>
          #{message.sequence} · {message.elapsedSeconds.toFixed(1)} s
        </span>
      </div>
      <p className="mt-2 text-[11px] leading-5 text-slate">
        {message.content ?? `Content unavailable: ${message.omissionReason ?? "not retained"}`}
      </p>
      <div className="mt-3 flex items-center gap-2 text-[9px] font-semibold uppercase tracking-wide text-brand">
        <MessageSquareText size={12} /> {message.category.replace("_", " ")}
      </div>
    </button>
  );
}

export function ToolExecutionCard({
  tool,
  selected,
  onClick,
}: {
  tool: ToolExecution;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full rounded-lg border p-3 text-left ${selected ? "border-brand bg-brand-soft/60" : "border-line bg-white hover:bg-canvas"}`}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="text-xs font-semibold text-ink">{tool.name}</span>
        <StatePill state={tool.state} />
      </div>
      <div className="mt-1.5 text-[10px] text-slate">
        {tool.actor} ·{" "}
        {tool.durationSeconds === undefined
          ? "duration unavailable"
          : `${tool.durationSeconds.toFixed(1)} s`}
      </div>
    </button>
  );
}

export function KnowledgeSourceCard({ source }: { source: KnowledgeSource }) {
  return (
    <div className="rounded-xl border border-line bg-white p-4">
      <div className="flex items-center justify-between gap-3">
        <span className="rounded bg-brand-soft px-2 py-1 text-[9px] font-semibold text-brand">
          {source.id}
        </span>
        <span className="text-[10px] text-slate">
          {source.score === undefined ? "Score unavailable" : `Score ${source.score.toFixed(2)}`}
        </span>
      </div>
      <h4 className="mt-2 text-xs font-semibold">{source.title}</h4>
      <div className="mt-1 text-[9px] text-slate">{source.chunkId}</div>
      <p className="mt-3 text-[11px] leading-5 text-slate">
        {source.redacted ? "Excerpt redacted" : source.excerpt}
      </p>
      <div className="mt-3 border-t border-line pt-3 text-[9px] text-slate">
        {source.provenance}
      </div>
    </div>
  );
}

export function CandidateComparison({
  before,
  after,
  changes,
}: {
  before: CandidateVersion;
  after: CandidateVersion;
  changes: CandidateChange[];
}) {
  return (
    <Card className="p-5">
      <div className="flex items-center gap-2 text-sm font-semibold">
        {before.label}
        <ArrowRight size={15} className="text-slate" />
        {after.label}
        <span className="ml-auto text-[10px] font-medium text-slate">
          {changes.length} field changes
        </span>
      </div>
      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {changes.map((change) => (
          <div key={change.field} className="contents">
            <div className="rounded-lg border border-[#f3cccc] bg-[#fff7f7] p-3">
              <div className="text-[9px] font-semibold uppercase text-[#a94242]">Before · A</div>
              <div className="mt-2 text-[10px] font-semibold">{change.field}</div>
              <div className="mt-1 text-[11px] text-slate">{change.before ?? "Not present"}</div>
            </div>
            <div className="rounded-lg border border-[#bfe2d9] bg-[#f3fcfa] p-3">
              <div className="text-[9px] font-semibold uppercase text-teal">After · B</div>
              <div className="mt-2 text-[10px] font-semibold">{change.field}</div>
              <div className="mt-1 text-[11px] text-slate">{change.after ?? "Removed"}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="mt-4 rounded-lg bg-canvas p-3 text-[10px] text-slate">
        Estimated effort −1 h · capacity reserve +1 h · requirements unchanged · architecture
        unchanged.
      </div>
    </Card>
  );
}

export function ReviewPanel({ roadmapPath = "/roadmap" }: { roadmapPath?: string }) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Why this version?</h3>
        <StatePill state="approved" />
      </div>
      <p className="mt-1 text-[10px] text-slate">
        Review and validation are linked to candidate B.
      </p>
      <blockquote className="mt-4 border-l-2 border-teal pl-3 text-[11px] leading-5 text-slate">
        “Candidate B is feasible within capacity; persistence verification is included.”
      </blockquote>
      <div className="mt-4 space-y-2 text-[10px] text-slate">
        <div>#40 · Validation of candidate B</div>
        <div>#46 · Accepted planner publication</div>
        <div>#72 · Critic approval of B</div>
        <div>#80 · Final plan result</div>
      </div>
      <div className="mt-4 flex gap-2 rounded-lg bg-[#fff7e5] p-3 text-[10px] text-[#805113]">
        <AlertTriangle size={14} className="shrink-0" />
        An earlier approved candidate does not approve a later edited candidate.
      </div>
      <Link
        to={roadmapPath}
        className="mt-4 inline-flex items-center gap-1 text-[11px] font-semibold text-brand"
      >
        View final roadmap <ExternalLink size={12} />
      </Link>
    </Card>
  );
}

export function ExecutionBudget({ budgets }: { budgets: ExecutionBudgetRecord[] }) {
  return (
    <Card className="p-5">
      <h3 className="text-sm font-semibold">Execution budgets</h3>
      <p className="mt-1 text-[10px] text-slate">Charged counts, not inferred remaining work.</p>
      <div className="mt-4 space-y-4">
        {budgets.map((budget) => {
          const ratio =
            budget.consumed !== undefined && budget.configured
              ? Math.min(100, (budget.consumed / budget.configured) * 100)
              : 0;
          return (
            <div key={budget.label}>
              <div className="flex justify-between text-[10px]">
                <span className="font-medium">{budget.label}</span>
                <span className="text-slate">
                  {budget.consumed === undefined || budget.configured === undefined
                    ? "Unavailable"
                    : `${budget.consumed} / ${budget.configured}`}
                </span>
              </div>
              <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-table-head">
                <div className="h-full rounded-full bg-brand" style={{ width: `${ratio}%` }} />
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

export function ClarificationForm({
  questions,
  disabled = false,
  onSubmit,
}: {
  questions: { id: string; text: string }[];
  disabled?: boolean;
  onSubmit: (answers: ClarificationAnswer[]) => void;
}) {
  const boundedQuestions = questions.slice(0, 3);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  return (
    <form
      className="rounded-xl border border-[#ead49c] bg-[#fffbef] p-5"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(
          boundedQuestions.map((question) => ({
            questionId: question.id,
            answer: answers[question.id] ?? "",
          })),
        );
      }}
    >
      <h3 className="text-sm font-semibold">Clarification requested</h3>
      <p className="mt-1 text-[10px] text-slate">
        Up to 3 questions. Answers are limited to 1,000 characters and remain subject to backend
        limits.
      </p>
      <div className="mt-4 space-y-3">
        {boundedQuestions.map((question, index) => (
          <label key={question.id} className="block text-[10px] font-semibold">
            {index + 1}. {question.text}
            <textarea
              disabled={disabled}
              maxLength={1000}
              value={answers[question.id] ?? ""}
              onChange={(event) =>
                setAnswers((current) => ({ ...current, [question.id]: event.target.value }))
              }
              className="mt-2 min-h-20 w-full resize-y rounded-lg border border-line bg-white p-3 text-xs font-normal outline-none focus:border-brand"
            />
          </label>
        ))}
      </div>
      <Button type="submit" disabled={disabled} className="mt-4">
        Submit answers
      </Button>
    </form>
  );
}

export function ExecutionExportPanel({
  historical,
  onExport,
}: {
  historical: boolean;
  onExport: (request: JournalExportRequest) => void;
}) {
  const options: {
    title: string;
    format: JournalExportRequest["format"];
    label: string;
    description: string;
  }[] = [
    {
      title: "Complete journal",
      format: "json",
      label: "JSON",
      description: "Retained event sequence, artifacts, run metadata and redaction information.",
    },
    {
      title: "Event stream",
      format: "jsonl",
      label: "JSONL",
      description: "Lossless typed header, event and artifact rows for analysis.",
    },
    {
      title: "Run summary",
      format: "summary",
      label: "JSON",
      description: "Outcome, timestamps, reported metrics and configured execution limits.",
    },
  ];
  return (
    <Card className="p-5">
      <div className="flex items-center gap-2">
        <Download size={16} className="text-brand" />
        <h3 className="text-sm font-semibold">Download execution evidence</h3>
      </div>
      <p className="mt-1 text-[10px] text-slate">
        Choose a format for analysis or debugging. Preview backend exports are unavailable.
      </p>
      <div className="mt-4 space-y-3">
        {options.map((option) => (
          <div
            key={option.title}
            className="flex flex-col gap-3 rounded-xl border border-line p-4 sm:flex-row sm:items-center"
          >
            <FileJson size={20} className="text-brand" />
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold">
                {option.title}{" "}
                <span className="ml-2 rounded bg-table-head px-2 py-0.5 text-[9px] text-slate">
                  {option.label}
                </span>
              </div>
              <p className="mt-1 text-[10px] text-slate">{option.description}</p>
            </div>
            <Button
              variant="secondary"
              disabled
              onClick={() => onExport({ format: option.format })}
            >
              Unavailable
            </Button>
          </div>
        ))}
      </div>
      <div className="mt-4 flex gap-2 rounded-lg bg-[#fff7e5] p-3 text-[10px] leading-4 text-[#805113]">
        <LockKeyhole size={14} className="shrink-0" />
        Exports can contain private project text. Inspect before sharing.{" "}
        {historical ? "This historical run is read-only." : "Export never starts or retries a run."}
      </div>
    </Card>
  );
}

export function StatePill({ state }: { state: string }) {
  return (
    <span
      className={`inline-flex rounded px-2 py-1 text-[9px] font-semibold capitalize ${statusTone[state] ?? "bg-table-head text-slate"}`}
    >
      {state.replace(/_/g, " ")}
    </span>
  );
}

export function Definition({ label, value }: { label: string; value: string }) {
  return (
    <div className="mt-3 border-t border-line pt-3">
      <div className="text-[9px] font-semibold uppercase tracking-wide text-slate">{label}</div>
      <div className="mt-1 break-words text-[11px] text-ink">{value}</div>
    </div>
  );
}

export function EvidenceNotice({ children }: { children: string }) {
  return (
    <div className="flex gap-2 rounded-lg border border-line bg-canvas p-3 text-[10px] leading-4 text-slate">
      <Link2 size={13} className="mt-0.5 shrink-0" />
      {children}
    </div>
  );
}

export function ActivityDot({ active }: { active: boolean }) {
  return (
    <span
      className={`inline-block h-2 w-2 rounded-full ${active ? "bg-teal shadow-[0_0_0_4px_rgba(8,126,118,.12)]" : "bg-[#b9c3d0]"}`}
    />
  );
}

export function ElapsedObservation({ seconds }: { seconds?: number }) {
  return (
    <span className="inline-flex items-center gap-1 text-[10px] text-slate">
      <Clock3 size={11} />
      {seconds === undefined ? "Elapsed unavailable" : `${seconds.toFixed(1)} s observed`}
    </span>
  );
}
