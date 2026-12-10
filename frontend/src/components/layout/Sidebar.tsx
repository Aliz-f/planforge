import { NavLink, useLocation } from "react-router";
import { routeIdentity, runPath, selectedProject } from "@/app/routeIdentity.mjs";

const workspaceLinks = [
  { label: "Overview", to: "/" },
  { label: "New plan", to: "/planning/new" },
  { label: "Saved projects", to: "/#projects" },
];

export function Sidebar({ open, onNavigate, preview = false }: { open: boolean; onNavigate: () => void; preview?: boolean }) {
  const location = useLocation();
  const identity = routeIdentity(location.pathname);
  const projectId = selectedProject(location.pathname,location.search);
  const savedRoadmap = /^\/projects\/[^/]+\/revisions\/[0-9]+\/roadmap(?:\/[^/]+)?\/?$/.test(location.pathname) && projectId ? location.pathname.replace(/(\/roadmap)(?:\/[^/]+)?\/?$/,"$1") : null;
  const runLinks = [
    { label: "01  Execution Studio", to: runPath(identity, "execution") ?? "/execution" },
    { label: "02  Project Roadmap", to: runPath(identity, "roadmap") ?? savedRoadmap ?? "/roadmap" },
    { label: "Run history", to: projectId ? "/history?project="+encodeURIComponent(projectId) : "/history" },
  ];
  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 flex w-[232px] flex-col bg-sidebar p-4 text-white transition-transform lg:translate-x-0 ${
        open ? "translate-x-0" : "-translate-x-full"
      }`}
    >
      <div className="h-[66px]">
        <div className="text-[21px] font-bold leading-[1.35]">PLANFORGE</div>
        <div className="mt-0.5 text-[11px] text-sidebar-muted">AI engineering workspace</div>
      </div>
      <div className="rounded-[10px] bg-sidebar-panel p-3">
        <div className="text-[10px] font-semibold text-sidebar-muted">CURRENT PROJECT</div>
        <div className="mt-1.5 text-sm font-semibold">{projectId ?? (identity ? "Standalone" : "No project selected")}</div>
        <div className="mt-1.5 text-[11px] text-[#b2c4db]">{identity ? `Run ${identity.runId}` : "No run selected"}{preview ? " · sample" : ""}</div>
      </div>
      <NavGroup title="WORKSPACE" links={workspaceLinks} onNavigate={onNavigate} />
      <NavGroup title="CURRENT RUN" links={runLinks} onNavigate={onNavigate} />
      <div className="mt-auto">
        <NavLink
          to="/settings"
          className="flex h-10 items-center rounded-lg px-2.5 text-[13px] font-medium text-sidebar-text hover:bg-white/5"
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
    <div className="mt-3">
      <div className="flex h-[26px] items-center px-2.5 text-[10px] font-semibold text-sidebar-label">
        {title}
      </div>
      {links.map((link) => (
        <NavLink
          key={link.label}
          to={link.to}
          end={link.to === "/"}
          onClick={onNavigate}
          className={({ isActive }) => {
            const hash = link.to.includes("#") ? `#${link.to.split("#")[1]}` : "";
            const active = hash
              ? location.pathname === "/" && location.hash === hash
              : isActive && !(link.to === "/" && location.hash);
            return `flex h-10 items-center rounded-lg px-2.5 text-[13px] ${
              active
                ? "bg-sidebar-panel font-semibold text-white"
                : "font-medium text-sidebar-text hover:bg-white/5"
            }`;
          }}
        >
          {({ isActive }) => {
            const hash = link.to.includes("#") ? `#${link.to.split("#")[1]}` : "";
            const active = hash
              ? location.pathname === "/" && location.hash === hash
              : isActive && !(link.to === "/" && location.hash);
            return (
              <>
                <span
                  className={`mr-2.5 h-[18px] w-[3px] rounded-sm ${
                    active ? "bg-sidebar-accent" : "bg-transparent"
                  }`}
                />
                {link.label}
              </>
            );
          }}
        </NavLink>
      ))}
    </div>
  );
}
