import { Menu } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Outlet } from "react-router";
import { Sidebar } from "./Sidebar";

export function AppLayout({ preview = false, notice }: { preview?: boolean; notice?: ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-dvh bg-canvas text-ink">
      <a
        href="#main-content"
        className="fixed left-3 top-3 z-[60] -translate-y-20 rounded-lg bg-white px-4 py-2 text-xs font-semibold text-ink shadow-lg focus:translate-y-0"
      >
        Skip to main content
      </a>
      <button
        className="fixed left-3 top-3 z-40 rounded-lg bg-sidebar p-2 text-white lg:hidden"
        onClick={() => setSidebarOpen(true)}
        aria-label="Open navigation"
      >
        <Menu size={19} />
      </button>
      {sidebarOpen && (
        <button
          className="fixed inset-0 z-40 bg-slate-950/30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close navigation"
        />
      )}
      <Sidebar preview={preview} open={sidebarOpen} onNavigate={() => setSidebarOpen(false)} />
      <main id="main-content" tabIndex={-1} className="min-h-dvh lg:ml-[232px]">
        {preview && <div role="status" className="bg-amber-100 px-5 py-3 text-center text-sm font-semibold text-amber-950">Design preview — synthetic data only. No backend connection or real write operations.</div>}
        {notice}
        <Outlet />
      </main>
    </div>
  );
}
