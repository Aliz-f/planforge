import { Card } from "@/components/ui/Card";


export function Metric({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <Card className="p-4">
      <div className="text-[10px] text-slate">{label}</div>
      <div className="mt-1 text-[22px] font-bold">{value}</div>
      <div className="mt-1 text-[9px] text-slate">{note}</div>
    </Card>
  );
}
