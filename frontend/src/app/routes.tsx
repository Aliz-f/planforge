import { createBrowserRouter } from "react-router";
import { WorkspaceLayout } from "./WorkspaceLayout";
import { DeferredView } from "./FoundationPage";
import { WorkspaceOverview } from "../features/workspace/Overview";
import { PlanningPage } from "../features/workspace/Planning";
import { HistoryPage } from "../features/workspace/History";
import { SettingsPage } from "../features/workspace/Settings";
import { ExecutionStudio } from "../features/execution/ExecutionStudio";
import { RoadmapWorkspace,RevisionComparisonPage } from "../features/roadmap/RoadmapWorkspace";

export const router = createBrowserRouter([{ path: "/", Component: WorkspaceLayout, children: [
  { index: true, Component: WorkspaceOverview },
  { path: "planning/new", Component: PlanningPage },
  { path: "history", Component: HistoryPage },
  { path: "settings", Component: SettingsPage },
  { path: "execution", element: <DeferredView title="Select a run" stage="WEB.3" /> },
  { path: "roadmap", element: <DeferredView title="Select a plan" stage="WEB.4" /> },
  { path: "runs/:runId/execution/:view?", Component: ExecutionStudio },
  { path: "runs/:runId/roadmap/:view?", Component: RoadmapWorkspace },
  { path: "projects/:projectId/runs/:runId/execution/:view?", Component: ExecutionStudio },
  { path: "projects/:projectId/runs/:runId/roadmap/:view?", Component: RoadmapWorkspace },
  { path: "projects/:projectId/revisions/:revision/roadmap/:view?", Component: RoadmapWorkspace },
  { path: "projects/:projectId/revisions/compare", Component: RevisionComparisonPage },
  { path: "*", element: <DeferredView title="Page not found" stage="" /> },
]}]);
