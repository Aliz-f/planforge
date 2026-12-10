import { Card } from "@/components/ui/Card";
import {
previewBudgets,
previewTokenSeries
} from "@/preview/mocks/executionPreviewData";
import {
Bar,
BarChart,
CartesianGrid,
Legend,
ResponsiveContainer,
Tooltip,
XAxis,
YAxis,
} from "recharts";
import {
ExecutionBudget,
MetricCard
} from "./components/ExecutionComponents";


export function MetricsView() {
  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Wall time" value="36.1 s" note="Observed end to end" />
        <MetricCard label="Model turns" value="9" note="Reported model responses: 9" />
        <MetricCard label="Input tokens" value="28,250" note="Reported total" />
        <MetricCard
          label="Output tokens"
          value="5,659"
          note="Reported total · monetary cost unavailable"
        />
      </div>
      <div className="grid gap-5 xl:grid-cols-[1.45fr_0.65fr]">
        <Card className="p-5">
          <h2 className="text-sm font-semibold">Token usage</h2>
          <p className="mt-1 text-[10px] text-slate">
            Reported usage by response · synthetic sample breakdown
          </p>
          <div className="mt-5 h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={previewTokenSeries}
                margin={{ top: 5, right: 5, bottom: 0, left: -20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e7ebf1" vertical={false} />
                <XAxis
                  dataKey="turn"
                  tick={{ fontSize: 9, fill: "#58677c" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis tick={{ fontSize: 9, fill: "#58677c" }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ border: "1px solid #dfe5ed", borderRadius: 8, fontSize: 11 }}
                />
                <Legend wrapperStyle={{ fontSize: 10 }} />
                <Bar
                  dataKey="input"
                  name="Input tokens"
                  stackId="tokens"
                  fill="#3156d3"
                  radius={[0, 0, 2, 2]}
                />
                <Bar
                  dataKey="output"
                  name="Output tokens"
                  stackId="tokens"
                  fill="#77a1ff"
                  radius={[2, 2, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <ExecutionBudget budgets={previewBudgets} />
      </div>
      <Card className="overflow-hidden">
        <div className="border-b border-line p-4">
          <h2 className="text-sm font-semibold">Evidence completeness</h2>
          <p className="mt-1 text-[10px] text-slate">
            Missing observations remain unavailable rather than zero.
          </p>
        </div>
        <div className="overflow-x-auto">
          <div className="min-w-[650px]">
            <div className="grid grid-cols-[1.2fr_1fr_1fr_1.4fr] gap-3 bg-table-head px-4 py-2 text-[9px] font-semibold uppercase text-slate">
              <span>Measure</span>
              <span>Observed</span>
              <span>Coverage</span>
              <span>Meaning</span>
            </div>
            {[
              ["Reported token usage", "33,909 total", "9 / 9 responses", "Input + output"],
              ["Transport activity", "9 attempts", "Recorded", "No retry observed"],
              ["Journal", "80 events · 6 artifacts", "Detailed", "Redactions retained per event"],
              ["Monetary cost", "Unavailable", "Not reported", "Not fabricated from token counts"],
            ].map((row) => (
              <div
                key={row[0]}
                className="grid grid-cols-[1.2fr_1fr_1fr_1.4fr] gap-3 border-t border-line px-4 py-3 text-[10px] text-slate"
              >
                <strong className="text-ink">{row[0]}</strong>
                {row.slice(1).map((cell) => (
                  <span key={cell}>{cell}</span>
                ))}
              </div>
            ))}
          </div>
        </div>
      </Card>
    </div>
  );
}
