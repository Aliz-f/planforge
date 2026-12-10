import { ChevronLeft, ChevronRight } from "lucide-react";

export function Pagination({ label }: { label: string }) {
  return (
    <nav
      className="flex items-center gap-1 text-[11px] text-slate"
      aria-label={`${label} pagination`}
    >
      <button
        className="rounded border border-line bg-white p-1 disabled:opacity-40"
        disabled
        aria-label="Previous page"
      >
        <ChevronLeft size={13} />
      </button>
      <span className="px-1">1 / 1</span>
      <button
        className="rounded border border-line bg-white p-1 disabled:opacity-40"
        disabled
        aria-label="Next page"
      >
        <ChevronRight size={13} />
      </button>
    </nav>
  );
}
