import { PlaceholderPage } from "@/components/layout/PlaceholderPage";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import {
previewRevisionDifferences,
previewRevisions
} from "@/preview/mocks/roadmapPreviewData";
import { Link,useParams,useSearchParams } from "react-router";
import {
RevisionComparison,
RevisionSelector,
RoadmapLayout
} from "./components/RoadmapComponents";


export function RevisionComparisonPage() {
  const { projectId } = useParams();
  const [params, setParams] = useSearchParams();
  const before = Number(params.get("before") ?? 1);
  const after = Number(params.get("after") ?? 2);
  const beforeRevision =
    previewRevisions.find((item) => item.revision === before);
  const afterRevision =
    previewRevisions.find((item) => item.revision === after);
  const current = previewRevisions.find((item) => item.current) ?? previewRevisions[1];
  if (projectId !== "task-manager-api" || !beforeRevision || !afterRevision || before === after || before !== 1 || after !== 2) {
    return <PlaceholderPage title="Comparison unavailable" section="Only the exact 1 → 2 synthetic comparison is supplied" />;
  }
  const setRevision = (key: "before" | "after", revision: number) =>
    setParams((currentParams) => {
      const next = new URLSearchParams(currentParams);
      next.set(key, String(revision));
      return next;
    });
  return (
    <RoadmapLayout
      projectId={projectId}
      runId={afterRevision.acceptedRunId}
      activeView="compare"
      title="Project revisions"
      description="Compare immutable accepted project snapshots. This is separate from changes within a single execution."
    >
      <div className="space-y-5">
        <div className="text-[10px] font-semibold text-teal">
          Saved projects &nbsp;/&nbsp; Task Manager API &nbsp;/&nbsp; Compare revisions
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <RevisionSelector
            label="Before"
            revisions={previewRevisions}
            value={beforeRevision.revision}
            exclude={afterRevision.revision}
            onChange={(revision) => setRevision("before", revision)}
          />
          <RevisionSelector
            label="After"
            revisions={previewRevisions}
            value={afterRevision.revision}
            exclude={beforeRevision.revision}
            onChange={(revision) => setRevision("after", revision)}
          />
        </div>
        <div className="grid gap-5 xl:grid-cols-[1.45fr_0.75fr]">
          <Card className="p-5">
            <h2 className="text-lg font-semibold">Changes between saved snapshots</h2>
            <p className="mt-1 text-[10px] text-slate">
              Exact stable-ID field comparisons; earlier snapshots remain immutable. Different
              wording is not treated as semantic equivalence.
            </p>
            <div className="mt-4">
              <RevisionComparison differences={previewRevisionDifferences} />
            </div>
            <Button variant="secondary" disabled className="mt-4">
              Complete JSON diff unavailable
            </Button>
          </Card>
          <Card className="p-5">
            <h2 className="text-lg font-semibold">Change impact</h2>
            <p className="mt-1 text-[10px] text-slate">
              Revision {beforeRevision.revision} → Revision {afterRevision.revision}
            </p>
            <div className="mt-3 text-3xl font-bold text-teal">
              +{afterRevision.effortHours - beforeRevision.effortHours} h
            </div>
            <p className="mt-1 text-[10px] text-slate">
              {beforeRevision.effortHours} h → {afterRevision.effortHours} h total effort
            </p>
            <div className="mt-4 border-t border-line pt-3 text-xs font-semibold">
              <p>
                +{afterRevision.requirementCount - beforeRevision.requirementCount} mandatory
                requirement
              </p>
              <p className="mt-3">
                +{afterRevision.taskCount - beforeRevision.taskCount} planned task
              </p>
              <p className="mt-3">Architecture preserved</p>
            </div>
            <div className="mt-4 rounded-lg bg-[#fff3dc] p-3 text-[10px] text-slate">
              <strong className="block text-[#a96815]">Keep revisions distinct</strong>A historical
              revision cannot overwrite or replace the latest project state.
            </div>
            <Link
              to={`/planning/new?context=project&project=${projectId}`}
              className="mt-4 flex justify-center rounded-lg bg-teal p-2.5 text-[10px] font-semibold text-white"
            >
              Continue current revision
            </Link>
          </Card>
        </div>
        <Card className="p-5">
          <h2 className="text-sm font-semibold">
            Trace each revision to its accepted planning run
          </h2>
          <div className="mt-3 flex flex-wrap gap-3">
            <Link
              to={`/projects/${projectId}/runs/${beforeRevision.acceptedRunId}/execution/overview`}
              className="rounded-lg border border-line px-4 py-2 text-[10px] font-semibold"
            >
              Open revision {beforeRevision.revision} evidence
            </Link>
            <Link
              to={`/projects/${projectId}/runs/${afterRevision.acceptedRunId}/execution/overview`}
              className="rounded-lg border border-line px-4 py-2 text-[10px] font-semibold"
            >
              Open revision {afterRevision.revision} evidence
            </Link>
            <Link
              to={`/projects/${projectId}/runs/${afterRevision.acceptedRunId}/roadmap/overview`}
              className="rounded-lg bg-teal px-4 py-2 text-[10px] font-semibold text-white"
            >
              Open revision {afterRevision.revision} roadmap
            </Link>
          </div>
        </Card>
      </div>
    </RoadmapLayout>
  );
}
