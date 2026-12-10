import {
previewRevisions,
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import type {
PlanExportRequest,
SaveOperationState
} from "@/preview/types/roadmap";
import { useState } from "react";
import {
PlanExportPanel,
PlanProvenance,
RevisionHistory,
SaveConsentPanel
} from "./components/RoadmapComponents";


export function SaveExportView({ projectId, runId }: { projectId: string; runId: string }) {
  const plan = previewRoadmapPlan;
  const [consent, setConsent] = useState(false);
  const [operationState, setOperationState] = useState<SaveOperationState>("idle");
  const [notice, setNotice] = useState("");
  const simulateUnavailableSave = () => {
    setOperationState("rejected");
    setNotice("Backend save is unavailable in this preview. No project revision was created.");
  };
  const exportUnavailable = (_request: PlanExportRequest) =>
    setNotice(
      "Backend plan exports are unavailable in this preview. No write or planning action occurred.",
    );
  return (
    <div className="space-y-5">
      <PlanProvenance provenance={plan.provenance} />
      <div className="grid gap-5 xl:grid-cols-2">
        <SaveConsentPanel
          plan={plan}
          consent={consent}
          onConsent={setConsent}
          operationState={operationState}
          onSave={simulateUnavailableSave}
        />
        <PlanExportPanel
          onExport={exportUnavailable}
          executionExportPath={`/projects/${projectId}/runs/${runId}/execution/export`}
        />
      </div>
      {notice && (
        <div className="rounded-lg border border-line bg-white p-3 text-[10px] text-slate">
          {notice}
        </div>
      )}
      <RevisionHistory
        revisions={previewRevisions}
        comparePath={`/projects/${projectId}/revisions/compare?before=1&after=2`}
      />
    </div>
  );
}
