import {
Filter,
Search
} from "lucide-react";


export function SearchField({
  value,
  onChange,
  placeholder,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
}) {
  return (
    <label className="flex h-9 min-w-[190px] items-center gap-2 rounded-lg border border-line bg-white px-3 text-slate">
      <Search size={13} />
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        className="min-w-0 flex-1 bg-transparent text-[10px] text-ink outline-none"
      />
    </label>
  );
}

export function FilterSelect({
  value,
  onChange,
  label,
  children,
}: {
  value: string;
  onChange: (value: string) => void;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label className="relative">
      <span className="sr-only">Filter by {label}</span>
      <Filter className="pointer-events-none absolute left-3 top-2.5 text-slate" size={12} />
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-9 appearance-none rounded-lg border border-line bg-white pl-8 pr-7 text-[10px] text-ink outline-none"
      >
        {children}
      </select>
    </label>
  );
}

export function PayloadBlock({ title, payload }: { title: string; payload?: Record<string, unknown> }) {
  return (
    <div>
      <div className="mb-2 text-[9px] font-semibold uppercase tracking-wide text-slate">
        {title}
      </div>
      <pre className="min-h-32 overflow-auto rounded-lg bg-sidebar p-4 text-[10px] leading-5 text-[#d9e4f2]">
        {payload ? JSON.stringify(payload, null, 2) : "Unavailable"}
      </pre>
    </div>
  );
}
