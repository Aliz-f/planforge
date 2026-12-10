import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Pagination } from "@/components/ui/Pagination";
import type { Project } from "@/preview/types/domain";
import { useNavigate } from "react-router";

export function ProjectLibrary({ projects }: { projects: Project[] }) {
  const navigate = useNavigate();

  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-ink">Your projects</h2>
          <p className="mt-2 text-xs text-slate">
            Current immutable revision and linked accepted planning run
          </p>
        </div>
        <Pagination label="Projects" />
      </div>
      {projects.map((project) => (
        <article key={project.id} className="mt-3 rounded-[9px] border border-line bg-canvas p-3.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <h3 className="text-[17px] font-semibold text-ink">{project.name}</h3>
            <Badge>Revision {project.revision}</Badge>
          </div>
          <p className="mt-2 text-[13px] text-slate">
            {project.plannedTasks} planned tasks · {project.estimatedHours} h ·{" "}
            {project.architecture} · accepted run {project.acceptedRun}
          </p>
          <div className="mt-2 flex flex-wrap gap-2.5">
            <Button
              variant="teal"
              className="w-40"
              onClick={() =>
                navigate(
                  `/projects/${project.id}/runs/${project.acceptedRun.replace("#", "")}/roadmap/overview`,
                )
              }
            >
              Open roadmap
            </Button>
            <Button
              variant="secondary"
              className="w-[170px]"
              onClick={() => navigate(`/planning/new?context=project&project=${project.id}`)}
            >
              Continue project
            </Button>
            <Button
              variant="secondary"
              className="w-[170px]"
              onClick={() =>
                navigate(
                  `/projects/${project.id}/runs/${project.acceptedRun.replace("#", "")}/execution/overview`,
                )
              }
            >
              Review execution
            </Button>
            <Button
              variant="secondary"
              className="w-[170px]"
              onClick={() =>
                navigate(
                  `/projects/${project.id}/revisions/compare?before=1&after=${project.revision}`,
                )
              }
            >
              Compare revisions
            </Button>
          </div>
        </article>
      ))}
      <p className="mt-3 text-[11px] text-slate">
        Saved projects and diagnostic executions are different records.
      </p>
    </Card>
  );
}
