import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { StatePanel } from "@/components/ui/StatePanel";
import { RunHistoryTable } from "@/preview/features/history/RunHistoryTable";
import { ProjectLibrary } from "@/preview/features/projects/ProjectLibrary";
import { previewPlanForgeService } from "@/preview/services/planForgeService";
import type { PlanningRun,Project } from "@/preview/types/domain";
import { useEffect,useState } from "react";
import { useNavigate } from "react-router";

export function WorkspaceOverview() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [runs, setRuns] = useState<PlanningRun[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    Promise.all([previewPlanForgeService.getProjects(), previewPlanForgeService.getRuns()])
      .then(([projectPage, runPage]) => {
        setProjects(projectPage.items);
        setRuns(runPage.items);
      })
      .catch(() => setError(true));
  }, []);

  return (
    <div className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7">
      <PageHeader
        crumb="Workspace overview"
        title="Workspace overview"
        description="Choose a project to continue, open a previous run, or generate a standalone plan."
      />
      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <ActionCard
          title="Start new plan"
          description="Describe a software idea and generate a new roadmap."
          action="New planning request"
          onClick={() => navigate("/planning/new?context=standalone")}
        />
        <ActionCard
          title="Saved projects"
          description="Continue the latest revision and preserve accepted memory."
          action="Open projects"
          teal
          onClick={() =>
            document.getElementById("projects")?.scrollIntoView({ behavior: "smooth" })
          }
        />
        <ActionCard
          title="Past executions"
          description="Review exactly how an existing plan was produced."
          action="Browse executions"
          onClick={() => document.getElementById("history")?.scrollIntoView({ behavior: "smooth" })}
        />
      </div>
      <div id="projects" className="mt-3">
        {error ? (
          <StatePanel
            type="error"
            title="Preview data unavailable"
            message="The typed preview adapter could not be loaded."
          />
        ) : projects === null ? (
          <Card className="grid min-h-56 place-items-center">
            <Spinner label="Loading projects" />
          </Card>
        ) : projects.length === 0 ? (
          <StatePanel
            type="empty"
            title="No saved projects"
            message="Start a standalone plan to explore PlanForge."
          />
        ) : (
          <ProjectLibrary projects={projects} />
        )}
      </div>
      <div id="history" className="mt-3">
        {error ? (
          <StatePanel type="error" title="Preview history unavailable" message="The preview adapter could not be loaded." />
        ) : runs === null ? (
          <Card className="grid min-h-56 place-items-center">
            <Spinner label="Loading sessions" />
          </Card>
        ) : runs.length === 0 ? (
          <StatePanel
            type="empty"
            title="No planning sessions"
            message="Historical runs will appear here."
          />
        ) : (
          <RunHistoryTable runs={runs} />
        )}
      </div>
    </div>
  );
}

function ActionCard({
  title,
  description,
  action,
  teal = false,
  onClick,
}: {
  title: string;
  description: string;
  action: string;
  teal?: boolean;
  onClick: () => void;
}) {
  return (
    <Card className="flex min-h-[172px] flex-col p-4">
      <h2 className="text-lg font-semibold text-ink">{title}</h2>
      <p className="mt-2.5 text-[13px] text-slate">{description}</p>
      <Button className="mt-auto w-full" variant={teal ? "teal" : "primary"} onClick={onClick}>
        {action}
      </Button>
    </Card>
  );
}
