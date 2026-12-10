import { LoaderCircle } from "lucide-react";

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2">
      <LoaderCircle className="animate-spin" size={15} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
