import { Card } from "@/components/ui/Card";
import {
previewEvents
} from "@/preview/mocks/executionPreviewData";
import type { ExecutionEvent } from "@/preview/types/execution";
import { useState } from "react";
import { Link } from "react-router";
import {
EventInspector,
EventTimeline,
ExecutionGraph,
MetricCard,
StatePill
} from "./components/ExecutionComponents";


export function OverviewView({ eventsPath }: { eventsPath: string }) {
  const [selected, setSelected] = useState<ExecutionEvent>(
    previewEvents.find((event) => event.sequence === 40) ?? previewEvents[0],
  );
  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Elapsed time" value="36.1 s" note="Recorded wall duration" />
        <MetricCard label="Agent invocations" value="4" note="All four roles observed" />
        <MetricCard label="Native tools" value="5 / 5" note="Successful recorded returns" />
        <MetricCard label="Tokens" value="33,909" note="Reported input + output" />
      </div>
      <div className="grid gap-5 xl:grid-cols-[1.65fr_0.85fr]">
        <Card className="p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold">Agent collaboration map</h2>
              <p className="mt-1 text-[10px] text-slate">
                Parent-child span relationships, separate from chronological order.
              </p>
            </div>
            <StatePill state="accepted" />
          </div>
          <div className="mt-4">
            <ExecutionGraph />
          </div>
        </Card>
        <EventInspector event={selected} />
      </div>
      <Card className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold">Recent recorded activity</h2>
            <p className="mt-1 text-[10px] text-slate">Sequence is the ordering key.</p>
          </div>
          <Link className="text-[11px] font-semibold text-brand" to={eventsPath}>
            Open event stream
          </Link>
        </div>
        <EventTimeline
          events={previewEvents.slice(-7)}
          selectedSequence={selected.sequence}
          onSelect={setSelected}
          compact
        />
      </Card>
    </div>
  );
}
