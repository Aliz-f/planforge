import { Menu } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode, type KeyboardEvent } from "react";
import { Outlet, useLocation } from "react-router";
import { Sidebar } from "./Sidebar";
import type {RunIdentity} from "../../app/routeIdentity.mjs";

const desktopQuery = "(min-width: 64rem)";

export function AppLayout({ preview = false, notice, navigationRun }: { preview?: boolean; notice?: ReactNode; navigationRun?: RunIdentity|null }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [desktop, setDesktop] = useState(() => window.matchMedia(desktopQuery).matches);
  const opener = useRef<HTMLButtonElement>(null);
  const main = useRef<HTMLElement>(null);
  const location = useLocation();
  const lastPath = useRef(location.pathname);
  const mobileOpen = !desktop && sidebarOpen;
  useEffect(() => {
    const media = window.matchMedia(desktopQuery);
    function changed() {
      setDesktop(media.matches);
      setSidebarOpen(false);
    }
    media.addEventListener("change", changed);
    return () => media.removeEventListener("change", changed);
  }, []);
  useEffect(() => {
    if (mobileOpen) document.getElementById("close-workspace-navigation")?.focus();
  }, [mobileOpen]);
  useEffect(() => {
    if (lastPath.current === location.pathname) return;
    lastPath.current = location.pathname;
    if (mobileOpen) return;
    main.current?.focus({preventScroll:true});
    if (location.hash === "#projects") document.getElementById("projects")?.scrollIntoView();
    else window.scrollTo(0,0);
  }, [location.pathname, location.hash, mobileOpen]);
  function close(navigate = false) {
    setSidebarOpen(false);
    if (!mobileOpen) return;
    // Wait until React removes inert from the background.
    requestAnimationFrame(() => (navigate ? main.current : opener.current)?.focus());
  }
  function navigationKey(event: KeyboardEvent<HTMLElement>) {
    if (!mobileOpen) return;
    if (event.key === "Escape") {
      event.preventDefault();
      close();
    } else if (event.key === "Tab") {
      const nodes = [...event.currentTarget.querySelectorAll<HTMLElement>("button:not([disabled]),a[href]")].filter(node => node.getClientRects().length > 0);
      if (!nodes.length) return;
      const first = nodes[0], last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) {event.preventDefault();last.focus();}
      else if (!event.shiftKey && document.activeElement === last) {event.preventDefault();first.focus();}
    }
  }

  return (
    <div className="min-h-dvh bg-canvas text-ink">
      <div inert={mobileOpen}>
        <a
          href="#main-content"
          onClick={event => {event.preventDefault();main.current?.focus();main.current?.scrollIntoView({block:"start"});}}
          className="fixed left-3 top-3 z-[60] -translate-y-20 rounded-lg bg-white px-4 py-2 text-xs font-semibold text-ink shadow-lg focus:translate-y-0"
        >
          Skip to main content
        </a>
        <button
          ref={opener}
          type="button"
          className="fixed left-3 top-3 z-40 rounded-lg bg-sidebar p-2 text-white lg:hidden"
          onClick={() => setSidebarOpen(true)}
          aria-label="Open navigation"
          aria-controls="workspace-navigation"
          aria-expanded={mobileOpen}
        >
          <Menu size={19} aria-hidden="true" />
        </button>
      </div>
      {mobileOpen && <div className="fixed inset-0 z-40 bg-slate-950/30 lg:hidden" aria-hidden="true" onClick={() => close()} />}
      <Sidebar navigationRun={navigationRun} preview={preview} open={mobileOpen} desktop={desktop} onClose={() => close()} onNavigate={() => close(true)} onKeyDown={navigationKey} />
      <main ref={main} inert={mobileOpen} id="main-content" tabIndex={-1} className="min-h-dvh min-w-0 lg:ml-[232px]">
        {preview && <div role="status" className="bg-amber-100 px-5 py-3 text-center text-sm font-semibold text-amber-950">Design preview — synthetic data only. No backend connection or real write operations.</div>}
        {notice}
        <Outlet />
      </main>
    </div>
  );
}
