import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { routeIdentity, runPath } from "../src/app/routeIdentity.mjs";

const read = p => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
test("run navigation preserves exact route identities", () => {
  const i = routeIdentity("/projects/project-b/runs/abc123/execution/events");
  assert.deepEqual(i, {projectId:"project-b",runId:"abc123"});
  assert.equal(runPath(i,"roadmap"), "/projects/project-b/runs/abc123/roadmap");
  assert.equal(routeIdentity("/"), null);
  assert.equal(runPath(null,"execution"), null);
});
test("invalid encoded identity is not substituted", () => {
  for (const p of ["/projects/%XX/runs/r/execution", "/projects/a%2Fb/runs/r/roadmap", "/projects/a/runs/%00/execution", "/projects/a/runs/r/unknown"]) assert.equal(routeIdentity(p),null);
});
test("production source has no direct preview dependency", () => {
  const walk = (dir) => { for (const item of readdirSync(new URL(`../${dir}`,import.meta.url),{withFileTypes:true})) { const p=`${dir}/${item.name}`; if (p === "src/preview") continue; if(item.isDirectory()) walk(p); else if (/\.(tsx?|mjs)$/.test(p)) assert.doesNotMatch(read(p), /(?:from\s*|import\s*\()\s*["'][^"']*(?:preview\/|mocks\/)/, p); } };
  walk("src");
  assert.match(read("index.html"), /src\/main\.tsx/);
  assert.match(read("preview.html"), /src\/preview\/main\.tsx/);
});
test("dev server remains loopback-only with explicit local proxy", () => {
  const config=read("vite.config.ts");
  assert.match(config,/server: \{ host: "127\.0\.0\.1", port: 5173, strictPort: true, cors: false \}/);
  assert.doesNotMatch(config,/0\.0\.0\.0|proxy\s*:/);
  assert.match(config,/localApiProxy\(upstreamPort/);
});

test("preview run and plan cannot be aliased to an arbitrary URL or granted save by tab", () => {
  const execution=read("src/preview/features/execution/ExecutionStudio.tsx");
  const roadmap=read("src/preview/features/roadmap/RoadmapWorkspace.tsx");
  const save=read("src/preview/features/roadmap/SaveExportView.tsx");
  assert.match(execution,/projectId !== previewRun.projectId/);
  assert.match(execution,/runId !== previewLiveRun.runId/);
  assert.match(roadmap,/runId !== "042"/);
  assert.doesNotMatch(roadmap,/previewLiveRoadmapPlan/);
  assert.doesNotMatch(save,/previewLiveRoadmapPlan/);
  assert.match(save,/const plan = previewRoadmapPlan/);
});
test("production routes have no command service or preview imports", () => {
  const routes=read("src/app/routes.tsx");
  assert.doesNotMatch(routes,/preview|fetch\(|startPlanningRequest|useEffect|saveProject/);
  assert.match(routes,/SelectionPage/);
  assert.match(routes,/NotFoundPage/);
});

test("unselected workspaces provide read-only selection guidance, not obsolete stage placeholders", () => {
  const routes=read("src/app/routes.tsx"), page=read("src/app/FoundationPage.tsx");
  assert.match(routes, /path: "execution", element: <SelectionPage kind="execution"/);
  assert.match(routes, /path: "roadmap", element: <SelectionPage kind="roadmap"/);
  assert.doesNotMatch(page, /Not connected yet|Not available in this foundation|WEB\.[34]/);
  assert.doesNotMatch(page, /useEffect|fetch\(|commands\./);
  assert.match(page, /Open run history/);
  assert.match(page, /Open saved projects/);
});

test("dashboard is the only global task entry and preserves compatibility routes",()=>{const routes=read("src/app/routes.tsx"),sidebar=read("src/components/layout/Sidebar.tsx"),dashboard=read("src/features/workspace/Overview.tsx");assert.match(routes,/path: "planning\/new", Component: WorkspaceOverview/);assert.match(routes,/path: "history", Component: WorkspaceOverview/);assert.doesNotMatch(sidebar,/runPath|selectedProject|Last selected run|CURRENT RUN/);assert.match(sidebar,/label:"Dashboard"/);assert.match(dashboard,/aria-label="Dashboard views"/);assert.match(dashboard,/panel==="projects"/);});
