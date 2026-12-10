import { PlaceholderPage } from "@/components/layout/PlaceholderPage";
import {
previewLiveRun,
previewRun
} from "@/preview/mocks/executionPreviewData";
import { Link,Navigate,NavLink,useParams } from "react-router";
import { ChangesView } from "./ChangesView";
import {
CaptureModeIndicator,
RunStatus
} from "./components/ExecutionComponents";
import { EventsView } from "./EventsView";
import { ExportView } from "./ExportView";
import { LiveView } from "./LiveView";
import { MessagesView } from "./MessagesView";
import { MetricsView } from "./MetricsView";
import { OverviewView } from "./OverviewView";
import { ToolsView } from "./ToolsView";

const views = [
  { id: "overview", label: "Overview" },
  { id: "events", label: "Event stream" },
  { id: "messages", label: "Messages" },
  { id: "tools", label: "Tools" },
  { id: "changes", label: "Changes" },
  { id: "metrics", label: "Metrics" },
  { id: "export", label: "Export" },
] as const;

type StudioView = (typeof views)[number]["id"] | "live";

const viewDescriptions: Record<StudioView, string> = {
  overview: "Trace the recorded agent collaboration, tool calls, decisions and revisions.",
  events:
    "Follow observed sequence and parent/child relationships. Select any event to inspect its evidence.",
  messages: "Read observable messages in the context of their recorded tool spans.",
  tools:
    "Inspect tool dispatch, captured arguments, native output, validation and retrieved source evidence.",
  changes:
    "Compare recorded candidate artifacts and trace which validation or review applies to each version.",
  metrics:
    "Understand observed execution latency and charged budgets; missing observations remain unavailable.",
  export:
    "Export diagnostic evidence separately from the usable project plan. Review the capture policy first.",
  live: "Live planning session · evidence updates only as events are captured.",
};

export function ExecutionRedirect() {
  return <Navigate to="/projects/task-manager-api/runs/042/execution/overview" replace />;
}

export function ExecutionStudio() {
  const { projectId, runId, view = "overview" } = useParams();
  if (!projectId || !runId || projectId !== previewRun.projectId || (view === "live" ? runId !== previewLiveRun.runId : runId !== previewRun.runId)) {
    return <PlaceholderPage title="Synthetic execution unavailable" section="Exact preview fixture not found" />;
  }
  if (view !== "live" && !views.some((item) => item.id === view)) {
    return <PlaceholderPage title="Execution page not found" section="Execution Studio" />;
  }
  const activeView = view as StudioView;
  const run = activeView === "live" ? previewLiveRun : previewRun;
  const base = `/projects/${encodeURIComponent(projectId)}/runs/${encodeURIComponent(runId)}/execution`;
  const roadmapPath = `/projects/${encodeURIComponent(projectId)}/runs/${encodeURIComponent(runId)}/roadmap`;

  return (
    <div className="min-h-dvh">
      <header className="border-b border-line bg-white px-5 py-5 lg:px-8">
        <div className="mx-auto max-w-[1180px]">
          <div className="flex flex-col justify-between gap-4 xl:flex-row xl:items-start">
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-brand">
                Design sample · synthetic preview evidence
              </div>
              <h1 className="mt-1 text-[24px] font-semibold tracking-[-0.035em] text-ink">
                Execution Studio
              </h1>
              <p className="mt-1 max-w-2xl text-xs text-slate">{viewDescriptions[activeView]}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <RunStatus state={run.state} />
              <CaptureModeIndicator mode={run.captureMode} />
              {activeView !== "live" && (
                <Link
                  to={`/projects/${encodeURIComponent(projectId)}/runs/${previewLiveRun.runId}/execution/live`}
                  className="rounded-lg border border-line bg-white px-3 py-2 text-[10px] font-semibold text-brand hover:bg-brand-soft"
                >
                  Live-state sample
                </Link>
              )}
              <div className="rounded-lg border border-line bg-canvas px-3 py-2 text-[10px] text-slate">
                <strong className="text-ink">{run.projectName}</strong> · Revision {run.revision} ·
                Run #{run.runId}
              </div>
            </div>
          </div>
          <div className="mt-5 flex flex-col gap-2 xl:flex-row xl:items-center xl:justify-between">
            <div className="flex min-w-0 items-center gap-2 overflow-x-auto rounded-lg bg-canvas p-1">
              {views.map((item) => (
                <NavLink
                  key={item.id}
                  to={`${base}/${item.id}`}
                  className={({ isActive }) =>
                    `shrink-0 rounded-md px-3 py-2 text-[11px] font-semibold transition-colors ${isActive && activeView !== "live" ? "bg-brand-soft text-brand" : "text-slate hover:bg-white"}`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </div>
            <div className="flex items-center gap-2 text-[10px] text-slate">
              <Link
                to={`${roadmapPath}/overview`}
                className="rounded-lg border border-line bg-white px-3 py-2 font-semibold text-ink hover:bg-canvas"
              >
                02 · Project Roadmap
              </Link>
              {activeView !== "live" && (
                <span className="hidden md:inline">Historical · read-only</span>
              )}
            </div>
          </div>
        </div>
      </header>
      <section className="mx-auto max-w-[1180px] p-5 lg:p-8">
        {activeView === "overview" && <OverviewView eventsPath={`${base}/events`} />}
        {activeView === "events" && <EventsView />}
        {activeView === "messages" && <MessagesView base={base} />}
        {activeView === "tools" && <ToolsView />}
        {activeView === "changes" && <ChangesView roadmapPath={`${roadmapPath}/overview`} />}
        {activeView === "metrics" && <MetricsView />}
        {activeView === "export" && <ExportView roadmapPath={`${roadmapPath}/save`} />}
        {activeView === "live" && <LiveView completedPath={`/projects/${encodeURIComponent(projectId)}/runs/${previewRun.runId}/execution/overview`} />}
      </section>
    </div>
  );
}
