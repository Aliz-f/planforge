import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Dialog } from "@/components/ui/Dialog";
import {
previewEvents
} from "@/preview/mocks/executionPreviewData";
import type { RunState } from "@/preview/types/execution";
import {
CheckCircle2,
RefreshCw,
ServerOff,
XCircle
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import {
ActivityDot,
ClarificationForm,
Definition,
ElapsedObservation,
EventTimeline,
ExecutionGraph,
RunStatus,
StatePill
} from "./components/ExecutionComponents";


type LivePreviewState =
  | "queued"
  | "running"
  | "waiting_for_clarification"
  | "reconnecting"
  | "failed"
  | "cancelled"
  | "timed_out"
  | "completed";

export function LiveView({ completedPath }: { completedPath: string }) {
  const [previewState, setPreviewState] = useState<LivePreviewState>("running");
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancellationRequested, setCancellationRequested] = useState(false);
  const [clarificationNotice, setClarificationNotice] = useState("");
  const shownEvents = previewEvents.filter((event) => event.sequence <= 35);
  const stateForBadge: RunState = cancellationRequested
    ? "cancellation_requested"
    : previewState === "reconnecting"
      ? "running"
      : previewState;
  return (
    <div className="space-y-5">
      <Card className="border-brand/25 bg-gradient-to-r from-brand-soft to-white p-5">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wide text-brand">
              <ActivityDot active={previewState === "running"} />
              Synthetic live-state example
            </div>
            <p className="mt-2 max-w-3xl text-xs text-slate">
              This preview displays an illustrative intermediate observation. The status selector demonstrates UI states, not actual execution transitions.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-[9px] font-semibold uppercase text-slate">
              Preview state
              <select
                value={previewState}
                onChange={(event) => {
                  setPreviewState(event.target.value as LivePreviewState);
                  setCancellationRequested(false);
                }}
                className="ml-2 rounded-lg border border-line bg-white px-3 py-2 text-[10px] normal-case text-ink"
              >
                <option value="queued">Queued</option>
                <option value="running">Running</option>
                <option value="waiting_for_clarification">Waiting for clarification</option>
                <option value="reconnecting">Reconnecting</option>
                <option value="failed">Failed</option>
                <option value="cancelled">Cancelled</option>
                <option value="timed_out">Timed out</option>
                <option value="completed">Completed</option>
              </select>
            </label>
            <RunStatus state={stateForBadge} />
          </div>
        </div>
      </Card>

      {previewState === "reconnecting" && <ConnectionPanel />}
      {previewState === "queued" && (
        <LiveStateNotice
          title="Run queued"
          message="No agent activity or elapsed work is inferred before the backend records a start event."
        />
      )}
      {previewState === "waiting_for_clarification" && (
        <ClarificationForm
          questions={[
            { id: "q1", text: "Should the persistence adapter target SQLite or PostgreSQL?" },
            { id: "q2", text: "Is API authentication required in this revision?" },
          ]}
          onSubmit={() =>
            setClarificationNotice(
              "Preview only: answers were validated locally but were not submitted to a backend.",
            )
          }
        />
      )}
      {clarificationNotice && (
        <div
          role="status"
          className="rounded-lg border border-line bg-white p-3 text-[10px] text-slate"
        >
          {clarificationNotice}
        </div>
      )}
      {previewState === "failed" && <TerminalPanel state="failed" />}
      {previewState === "cancelled" && <TerminalPanel state="cancelled" />}
      {previewState === "timed_out" && <TerminalPanel state="timed_out" />}
      {previewState === "completed" && (
        <TerminalPanel state="completed" completedPath={completedPath} />
      )}

      <div className="grid gap-5 xl:grid-cols-[1.45fr_0.65fr]">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Incremental collaboration map</h2>
              <p className="mt-1 text-[10px] text-slate">
                Only observed nodes and spans are shown.
              </p>
            </div>
            <ElapsedObservation seconds={23.2} />
          </div>
          <div className="mt-4">
            <ExecutionGraph live />
          </div>
        </Card>
        <Card className="p-5">
          <h2 className="text-sm font-semibold">Session control</h2>
          <Definition label="Observed elapsed" value="23.2 seconds" />
          <Definition
            label="Current native call"
            value="consult_planner · awaiting recorded return"
          />
          <Definition label="Final validity" value="Unavailable while run is active" />
          <Definition label="Reconnect position" value="After sequence #35" />
          <div className="mt-4 space-y-2">
            <Button
              variant="secondary"
              className="w-full"
              disabled={cancellationRequested || previewState !== "running"}
              onClick={() => setCancelOpen(true)}
            >
              {cancellationRequested ? "Sample cancellation requested" : "Preview cancellation"}
            </Button>
            <Button className="w-full" disabled>
              Result locked
            </Button>
            {previewState === "failed" && (
              <Button variant="secondary" className="w-full" disabled>
                <RefreshCw size={13} />
                Explicit retry unavailable
              </Button>
            )}
          </div>
          <p className="mt-3 text-[9px] leading-4 text-slate">
            Cancellation is cooperative. The run may emit terminal evidence before stopping. Routes
            never auto-start or retry execution.
          </p>
        </Card>
      </div>
      <Card className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold">Latest recorded activity</h2>
            <p className="mt-1 text-[10px] text-slate">
              Illustrative intermediate state · sequence ordered
            </p>
          </div>
          <span className="inline-flex items-center gap-2 text-[10px] text-teal">
            <ActivityDot active />
            Static example evidence
          </span>
        </div>
        <EventTimeline events={shownEvents} compact />
      </Card>
      <div className="flex flex-col items-start justify-between gap-3 rounded-xl bg-sidebar p-4 text-white sm:flex-row sm:items-center">
        <div>
          <div className="text-xs font-semibold">Prototype demo only</div>
          <div className="mt-1 text-[10px] text-sidebar-muted">
            This preview does not invoke an LLM or fabricate events with timers.
          </div>
        </div>
        <Link
          to={completedPath}
          className="rounded-lg bg-white px-4 py-2 text-[10px] font-semibold text-ink"
        >
          Preview completed example
        </Link>
      </div>
      <Dialog
        open={cancelOpen}
        title="Request cooperative cancellation?"
        onClose={() => setCancelOpen(false)}
      >
        <p className="text-xs leading-5 text-slate">
          This requests cancellation; it does not imply the run stopped. A terminal cancelled,
          failed, or completed event must still be recorded by the backend.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setCancelOpen(false)}>
            Keep running
          </Button>
          <Button
            onClick={() => {
              setCancellationRequested(true);
              setCancelOpen(false);
            }}
          >
            Request cancellation
          </Button>
        </div>
      </Dialog>
    </div>
  );
}

export function ConnectionPanel() {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-[#ead49c] bg-[#fffbef] p-4 sm:flex-row sm:items-center">
      <ServerOff size={18} className="text-[#9a6210]" />
      <div className="flex-1">
        <div className="text-xs font-semibold">Reconnecting to live evidence</div>
        <div className="mt-1 text-[10px] text-slate">
          No new activity is inferred while disconnected. Resume requests events after sequence #35,
          then falls back to bounded polling.
        </div>
      </div>
      <StatePill state="dispatched" />
    </div>
  );
}

export function TerminalPanel({
  state,
  completedPath,
}: {
  state: "failed" | "cancelled" | "timed_out" | "completed";
  completedPath?: string;
}) {
  const completed = state === "completed";
  const copy = {
    failed: [
      "Run failed",
      "Retry is explicit and unavailable in this preview. Recorded evidence remains inspectable.",
    ],
    cancelled: [
      "Run cancelled",
      "Cooperative cancellation reached a recorded terminal state. No result is inferred.",
    ],
    timed_out: [
      "Run timed out",
      "A timeout does not establish whether another backend operation completed. Inspect recorded evidence before an explicit retry.",
    ],
    completed: [
      "Run completed",
      "A terminal result was recorded. Open the historical view to inspect accepted evidence.",
    ],
  }[state];
  return (
    <div
      className={`flex flex-col gap-3 rounded-xl border p-4 sm:flex-row sm:items-center ${completed ? "border-[#bfe2d9] bg-[#f3fcfa]" : "border-[#efc6c6] bg-[#fff7f7]"}`}
    >
      {completed ? (
        <CheckCircle2 size={18} className="text-teal" />
      ) : (
        <XCircle size={18} className="text-[#b83939]" />
      )}
      <div className="flex-1">
        <div className="text-xs font-semibold">{copy[0]}</div>
        <div className="mt-1 text-[10px] text-slate">{copy[1]}</div>
      </div>
      {completedPath && (
        <Link className="text-[10px] font-semibold text-brand" to={completedPath}>
          Open historical run
        </Link>
      )}
    </div>
  );
}

export function LiveStateNotice({ title, message }: { title: string; message: string }) {
  return (
    <div role="status" className="rounded-xl border border-line bg-white p-4">
      <div className="text-xs font-semibold">{title}</div>
      <div className="mt-1 text-[10px] text-slate">{message}</div>
    </div>
  );
}
