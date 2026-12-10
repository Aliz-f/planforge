import { PlaceholderPage } from "@/components/layout/PlaceholderPage";
import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import { Info } from "lucide-react";
import { Navigate,useParams } from "react-router";
import { ArchitectureView } from "./ArchitectureView";
import {
RoadmapLayout
} from "./components/RoadmapComponents";
import { RequirementsView } from "./RequirementsView";
import { ReviewView } from "./ReviewView";
import { RoadmapOverview } from "./RoadmapOverview";
import { SaveExportView } from "./SaveExportView";
import { TaskPlanner } from "./TaskPlanner";

const descriptions: Record<string, string> = {
  overview: "The accepted development plan, organized into actionable tasks and dependencies.",
  tasks: "Explore tasks in dependency waves, then inspect exactly what each work package requires.",
  requirements:
    "Check that mandatory requirements are covered by concrete tasks and understand what is deferred.",
  architecture:
    "Understand the selected architecture, responsibilities, alternatives and decisions without opening execution logs.",
  review:
    "Review the plan's documented risks, mitigations and independent Critic verdict before implementation.",
  save: "Keep this plan as an immutable project revision or download it without granting additional write access.",
};

export function RoadmapRedirect() {
  return <Navigate to="/projects/task-manager-api/runs/042/roadmap/overview" replace />;
}

export function RoadmapWorkspace() {
  const { projectId, runId, view = "overview" } = useParams();
  if (projectId !== "task-manager-api" || runId !== "042") {
    return <PlaceholderPage title="Synthetic roadmap unavailable" section="Exact preview fixture not found" />;
  }
  if (!Object.prototype.hasOwnProperty.call(descriptions, view)) {
    return <PlaceholderPage title="Roadmap page not found" section="Project Roadmap" />;
  }
  const activeView = view;
  const plan = previewRoadmapPlan;
  return (
    <RoadmapLayout
      projectId={projectId}
      runId={runId}
      activeView={activeView}
      description={descriptions[activeView]}
    >
      {plan.provenance.availability !== "complete" ? (
        <RoadmapState state={plan.provenance.availability} />
      ) : (
        <>
          {activeView === "overview" && <RoadmapOverview projectId={projectId} runId={runId} />}
          {activeView === "tasks" && <TaskPlanner projectId={projectId} runId={runId} />}
          {activeView === "requirements" && (
            <RequirementsView projectId={projectId} runId={runId} />
          )}
          {activeView === "architecture" && (
            <ArchitectureView projectId={projectId} runId={runId} />
          )}
          {activeView === "review" && <ReviewView projectId={projectId} runId={runId} />}
          {activeView === "save" && <SaveExportView projectId={projectId} runId={runId} />}
        </>
      )}
    </RoadmapLayout>
  );
}

function RoadmapState({ state }: { state: string }) {
  const text: Record<string, string> = {
    loading: "Loading authoritative roadmap…",
    incomplete: "Planning result is incomplete and is not presented as accepted.",
    unavailable: "Roadmap result is unavailable.",
    missing: "Required planning artifacts are missing.",
    expired: "Recorded result has expired.",
    error: "The roadmap could not be loaded.",
  };
  return (
    <Card className="grid min-h-[300px] place-items-center p-8 text-center">
      <div>
        <Info className="mx-auto text-slate" />
        <h2 className="mt-3 text-lg font-semibold capitalize">{state}</h2>
        <p className="mt-2 text-xs text-slate">{text[state] ?? "Roadmap state unavailable."}</p>
      </div>
    </Card>
  );
}

export { RevisionComparisonPage } from "./RevisionComparisonPage";
