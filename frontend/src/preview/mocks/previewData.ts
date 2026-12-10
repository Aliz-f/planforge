import type { PlanningRun, Project } from "@/preview/types/domain";

export const previewProjects: Project[] = [
  {
    id: "task-manager-api",
    name: "Task Manager API",
    revision: 2,
    acceptedRun: "#042",
    plannedTasks: 6,
    estimatedHours: 31,
    architecture: "modular monolith",
  },
];

export const previewRuns: PlanningRun[] = [
  {
    id: "#042",
    projectName: "Task Manager API",
    outcome: "Completed",
    elapsedSeconds: 36.1,
    captureMode: "Detailed",
    actionLabel: "Open roadmap / execution",
    actionPath: "/projects/task-manager-api/runs/042/roadmap/overview",
  },
  {
    id: "#041",
    projectName: "Task Manager API",
    outcome: "Incomplete",
    elapsedSeconds: 51.3,
    captureMode: "Detailed",
    actionLabel: "Review failure evidence",
    actionPath: "/projects/task-manager-api/runs/041/execution/overview",
  },
];

export const previewEmptyWorkspace = {
  projects: [] as Project[],
  runs: [] as PlanningRun[],
};
