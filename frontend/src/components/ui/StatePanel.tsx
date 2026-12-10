import { AlertCircle, Inbox } from "lucide-react";

export function StatePanel({
  type,
  title,
  message,
}: {
  type: "empty" | "error";
  title: string;
  message: string;
}) {
  const Icon = type === "error" ? AlertCircle : Inbox;
  return (
    <div
      className="grid min-h-32 place-items-center rounded-lg border border-dashed border-line bg-canvas p-6 text-center"
      role={type === "error" ? "alert" : "status"}
    >
      <div>
        <Icon className="mx-auto mb-2 text-slate" size={22} />
        <p className="font-semibold text-ink">{title}</p>
        <p className="mt-1 text-xs text-slate">{message}</p>
      </div>
    </div>
  );
}
