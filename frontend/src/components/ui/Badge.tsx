import type { ReactNode } from "react";

export function Badge({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex min-h-6 items-center rounded-md bg-teal-soft px-5 text-[10px] font-semibold text-teal">
      {children}
    </span>
  );
}
