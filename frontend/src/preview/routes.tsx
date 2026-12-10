import { createHashRouter, Navigate } from "react-router";
import { AppLayout } from "@/components/layout/AppLayout";
import { WorkspaceOverview } from "@/preview/features/workspace/WorkspaceOverview";
import { NewPlanningRequest } from "@/preview/features/planning/NewPlanningRequest";
import { PlaceholderPage } from "@/components/layout/PlaceholderPage";
import { ExecutionRedirect, ExecutionStudio } from "@/preview/features/execution/ExecutionStudio";
import {
  RevisionComparisonPage,
  RoadmapRedirect,
  RoadmapWorkspace,
} from "@/preview/features/roadmap/RoadmapWorkspace";

export const router = createHashRouter([
  {
    path: "/",
    element: <AppLayout preview />,
    children: [
      { index: true, Component: WorkspaceOverview },
      { path: "planning/new", Component: NewPlanningRequest },
      { path: "execution", Component: ExecutionRedirect },
      {
        path: "projects/:projectId/runs/:runId/execution/:view?",
        Component: ExecutionStudio,
      },
      { path: "roadmap", Component: RoadmapRedirect },
      {
        path: "projects/:projectId/runs/:runId/roadmap/:view?",
        Component: RoadmapWorkspace,
      },
      {
        path: "history",
        element: <PlaceholderPage title="Run history" section="History" />,
      },
      {
        path: "settings",
        element: <PlaceholderPage title="Settings & help" section="Workspace" />,
      },
      {
        path: "projects/compare",
        element: <NavigateToRevisionComparison />,
      },
      {
        path: "projects/:projectId/revisions/compare",
        Component: RevisionComparisonPage,
      },
      {
        path: "*",
        element: <PlaceholderPage title="Page not found" section="Workspace" />,
      },
    ],
  },
]);

function NavigateToRevisionComparison() {
  return <Navigate to="/projects/task-manager-api/revisions/compare?before=1&after=2" replace />;
}
