import {compactIdentity} from "../ui/format";
import { Link, NavLink, useLocation } from "react-router";
import type { KeyboardEventHandler } from "react";
import { X } from "lucide-react";
import { routeIdentity, runPath, selectedProject, type RunIdentity } from "@/app/routeIdentity.mjs";

const workspaceLinks = [
  { label: "Overview", to: "/" },
  { label: "New plan", to: "/planning/new" },
  { label: "Saved projects", to: "/#projects" },
];

export function Sidebar({ open, desktop, onClose, onNavigate, onKeyDown, preview = false, navigationRun }: { open: boolean; desktop: boolean; onClose: () => void; onNavigate: () => void; onKeyDown: KeyboardEventHandler<HTMLElement>; preview?: boolean; navigationRun?: RunIdentity|null }) {
  const location = useLocation();
  const exact = routeIdentity(location.pathname);
  const identity = exact ?? navigationRun ?? null;
  const projectId = selectedProject(location.pathname,location.search) ?? identity?.projectId ?? null;
  const savedRoadmap = /^\/projects\/[^/]+\/revisions\/[0-9]+\/roadmap(?:\/[^/]+)?\/?$/.test(location.pathname) && projectId ? location.pathname.replace(/(\/roadmap)(?:\/[^/]+)?\/?$/,"$1") : null;
  const runLinks = [
    { label: "01  Execution Studio", to: runPath(identity, "execution") ?? "/execution" },
    { label: "02  Project Roadmap", to: savedRoadmap ?? runPath(identity, "roadmap") ?? "/roadmap" },
    { label: "Run history", to: projectId ? "/history?project="+encodeURIComponent(projectId) : "/history" },
  ];
  return (
    <aside
      id="workspace-navigation"
      inert={!desktop&&!open}
      role={open?"dialog":undefined}
      aria-modal={open?true:undefined}
      aria-label="Workspace navigation"
      onKeyDown={onKeyDown}
      className={`fixed inset-y-0 left-0 z-50 flex w-[232px] flex-col overflow-y-auto bg-sidebar p-4 text-white lg:visible lg:translate-x-0 ${
        open ? "visible translate-x-0" : "invisible -translate-x-full"
      }`}
    >
      {open&&<button id="close-workspace-navigation" type="button" className="mb-2 self-end rounded p-2 focus-visible:ring-2 focus-visible:ring-focus lg:hidden" aria-label="Close navigation" onClick={onClose}><X size={20} aria-hidden="true"/></button>}
      <div className="pb-3">
        <div className="text-[21px] font-bold leading-[1.35]">PLANFORGE</div>
        <div className="mt-0.5 text-[11px] text-sidebar-muted">AI engineering workspace</div>
      </div>
      <div className="rounded-[10px] bg-sidebar-panel p-3">
        <div className="text-[10px] font-semibold text-sidebar-muted">CURRENT PROJECT</div>
        <div className="mt-1.5 break-words text-sm font-semibold">{projectId ?? (identity ? "Standalone" : "No project selected")}</div>
        <div className="mt-1.5 text-[11px] text-[#b2c4db]" title={identity?.runId}>{identity ? (exact?"Run ":"Last selected run ")+compactIdentity(identity.runId) : "No run selected"}{preview ? " · sample" : ""}</div>
      </div>
      <nav aria-label="PlanForge sections">
      <NavGroup title="WORKSPACE" links={workspaceLinks} onNavigate={onNavigate} />
      <NavGroup title="CURRENT RUN" links={runLinks} onNavigate={onNavigate} />
      </nav>
      <div className="mt-auto pt-3">
        <NavLink
          to="/settings"
          onClick={onNavigate}
          className="flex min-h-9 items-center rounded-lg px-2.5 text-[13px] font-medium text-sidebar-text hover:bg-white/5"
        >
          <span className="mr-2.5 h-[18px] w-[3px] rounded-sm" />
          Settings &amp; help
        </NavLink>
        <div className="mt-2 text-[10px] font-semibold text-sidebar-muted">LOCAL WORKSPACE</div>
        <div className="mt-3 text-[11px] text-sidebar-muted">{preview ? "Synthetic preview only" : "Private data · no auto-save"}</div>
      </div>
    </aside>
  );
}

function NavGroup({
  title,
  links,
  onNavigate,
}: {
  title: string;
  links: { label: string; to: string }[];
  onNavigate: () => void;
}) {
  const location = useLocation();
  return (
    <div className="mt-2">
      <div className="flex h-[22px] items-center px-2.5 text-[10px] font-semibold text-sidebar-label">
        {title}
      </div>
      {links.map(link => {
        const [destination, hash] = link.to.split("#");
        const path = destination.split("?")[0];
        const section = /\/(execution|roadmap)$/.test(path) && path !== "/execution" && path !== "/roadmap";
        const active = hash
          ? location.pathname === path && location.hash === "#" + hash
          : (location.pathname === path || (section && location.pathname.startsWith(path + "/")))
            && !(path === "/" && location.hash === "#projects");
        return <Link key={link.label} to={link.to} onClick={onNavigate}
          aria-current={active?"page":undefined}
          className={"flex min-h-9 items-center rounded-lg px-2.5 text-[13px] "+(active?"bg-sidebar-panel font-semibold text-white":"font-medium text-sidebar-text hover:bg-white/5")}>
          <span aria-hidden="true" className={"mr-2.5 h-[18px] w-[3px] rounded-sm "+(active?"bg-sidebar-accent":"bg-transparent")}/>
          {link.label}
        </Link>;
      })}
    </div>
  );
}
