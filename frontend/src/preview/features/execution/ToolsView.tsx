import { Card } from "@/components/ui/Card";
import {
previewSources,
previewTools
} from "@/preview/mocks/executionPreviewData";
import { useState } from "react";
import {
Definition,
EvidenceNotice,
KnowledgeSourceCard,
StatePill,
ToolExecutionCard
} from "./components/ExecutionComponents";
import { PayloadBlock } from "./ExecutionViewHelpers";

export function ToolsView() {
  const [selectedId, setSelectedId] = useState("tool-17");
  const selected = previewTools.find((tool) => tool.id === selectedId) ?? previewTools[0];
  return (
    <div className="space-y-5">
      <div className="grid gap-5 xl:grid-cols-[0.65fr_1.35fr]">
        <Card className="p-4">
          <h2 className="text-sm font-semibold">Native tool calls</h2>
          <p className="mt-1 text-[10px] text-slate">
            5 requested · 5 admitted · 5 dispatched · 5 returned
          </p>
          <div className="mt-4 space-y-2">
            {previewTools.map((tool) => (
              <ToolExecutionCard
                key={tool.id}
                tool={tool}
                selected={tool.id === selected.id}
                onClick={() => setSelectedId(tool.id)}
              />
            ))}
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[10px] font-semibold uppercase text-slate">
                Selected execution
              </div>
              <h3 className="mt-1 text-base font-semibold">{selected.name}</h3>
            </div>
            <StatePill state={selected.state} />
          </div>
          <p className="mt-1 text-[10px] text-slate">
            #{selected.requestedSequence} → #{selected.returnedSequence ?? "no return"} ·{" "}
            {selected.actor} · {selected.durationSeconds?.toFixed(1) ?? "duration unavailable"} s
          </p>
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <PayloadBlock title="Captured arguments" payload={selected.arguments} />
            <PayloadBlock title="Captured result" payload={selected.result} />
          </div>
          <Definition
            label="Validation"
            value={
              selected.validation ??
              (selected.error ? `Error: ${selected.error}` : "No separate validation record")
            }
          />
          <Definition label="Event references" value={selected.eventIds.join(", ")} />
          <div className="mt-4">
            <EvidenceNotice>
              Secret values are never displayed. Missing, redacted, or metadata-only payloads are
              labelled rather than reconstructed.
            </EvidenceNotice>
          </div>
        </Card>
      </div>
      <div>
        <div className="mb-3 flex items-end justify-between">
          <div>
            <h2 className="text-sm font-semibold">Knowledge evidence</h2>
            <p className="mt-1 text-[10px] text-slate">
              Query, source, chunk, score, excerpt, citation and provenance retained by #17.
            </p>
          </div>
          <StatePill state="returned" />
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {previewSources.map((source) => (
            <KnowledgeSourceCard key={source.id} source={source} />
          ))}
        </div>
        <div className="mt-3">
          <EvidenceNotice>
            Retrieval score and citation membership establish provenance, not correctness. MCP
            discovery or invocation records would show server, project context, read/write scope,
            outcome and event references here; none were recorded in this sample.
          </EvidenceNotice>
        </div>
      </div>
    </div>
  );
}
