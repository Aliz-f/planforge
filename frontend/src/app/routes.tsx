import { createBrowserRouter } from "react-router";
import { AppLayout } from "@/components/layout/AppLayout";
import { FoundationPage, DeferredView } from "./FoundationPage";

export const router = createBrowserRouter([{ path: "/", Component: AppLayout, children: [
  { index: true, Component: FoundationPage },
  { path: "planning/new", element: <DeferredView title="New planning request" stage="WEB.2E" /> },
  { path: "history", element: <DeferredView title="Run history" stage="WEB.2E" /> },
  { path: "settings", element: <DeferredView title="Settings & help" stage="WEB.2E" /> },
  { path: "execution", element: <DeferredView title="Select a run" stage="WEB.3" /> },
  { path: "roadmap", element: <DeferredView title="Select a plan" stage="WEB.4" /> },
  { path: "projects/:projectId/runs/:runId/execution/:view?", element: <DeferredView title="Execution Studio" stage="WEB.3" /> },
  { path: "projects/:projectId/runs/:runId/roadmap/:view?", element: <DeferredView title="Project Roadmap" stage="WEB.4" /> },
  { path: "projects/:projectId/revisions/compare", element: <DeferredView title="Revision comparison" stage="WEB.4" /> },
  { path: "*", element: <DeferredView title="Page not found" stage="" /> },
]}]);
