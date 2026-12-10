import { PlaceholderPage } from "@/components/layout/PlaceholderPage";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Dialog } from "@/components/ui/Dialog";
import { Spinner } from "@/components/ui/Spinner";
import { previewProjects } from "@/preview/mocks/previewData";
import { previewPlanForgeService } from "@/preview/services/planForgeService";
import type { CaptureMode,PlanningRequest } from "@/preview/types/domain";
import { Check,ChevronDown } from "lucide-react";
import { FormEvent,useMemo,useState } from "react";
import { useSearchParams } from "react-router";

const defaultDescription =
  "Build a local task manager API with task CRUD, input validation, user authentication and unit/integration tests. Prefer a modular monolith using Python, FastAPI and SQLite. Keep notifications optional.";

export function NewPlanningRequest() {
  const [searchParams] = useSearchParams();
  const selectedProject = searchParams.get("project");
  const initialExisting = searchParams.get("context") === "project";
  if ((selectedProject !== null && selectedProject !== previewProjects[0].id) || (initialExisting && selectedProject !== previewProjects[0].id)) {
    return <PlaceholderPage title="Synthetic project unavailable" section="Exact preview fixture not found" />;
  }
  return <PlanningRequestPreview key={searchParams.toString()} initialExisting={initialExisting} />;
}

function PlanningRequestPreview({ initialExisting }: { initialExisting: boolean }) {
  const [context, setContext] = useState<"standalone" | "existing">(
    initialExisting ? "existing" : "standalone",
  );
  const [description, setDescription] = useState(defaultDescription);
  const [effort, setEffort] = useState("40");
  const [critic, setCritic] = useState(false);
  const [clarification, setClarification] = useState(false);
  const [captureMode, setCaptureMode] = useState<CaptureMode>("Detailed");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [attempted, setAttempted] = useState(false);
  const project = previewProjects[0];
  const effortNumber = Number(effort);
  const valid = description.trim().length >= 20 && effortNumber > 0 && effortNumber <= 10000;
  const isExisting = context === "existing";
  const contextCopy = useMemo(
    () =>
      isExisting
        ? `${project.name} · revision ${project.revision}`
        : "Standalone plan · not linked to a saved project",
    [isExisting, project],
  );

  const changeContext = (next: "standalone" | "existing") => {
    setContext(next);
    if (next === "existing") setClarification(false);
  };

  async function submit(event: FormEvent) {
    event.preventDefault();
    setAttempted(true);
    if (!valid) return;
    const request: PlanningRequest = {
      context,
      projectId: isExisting ? project.id : undefined,
      description: description.trim(),
      effortHours: effortNumber,
      criticReview: critic,
      interactiveClarification: clarification,
      captureMode,
    };
    setSubmitting(true);
    try {
      await previewPlanForgeService.preparePreviewRequest(request);
      setSubmitted(true);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-[900px]">
        <Card className="p-4">
          <h2 className="text-xl font-semibold">Your project request</h2>
          <p className="mt-2 text-xs text-slate">
            Describe a standalone idea, or continue a saved project. Review the roadmap and execution after generation. Saving always requires explicit approval.
          </p>
          <form className="mt-3.5 space-y-3.5" onSubmit={submit} noValidate>
            <fieldset>
              <legend className="mb-2 text-xs font-semibold text-slate">Planning context</legend>
              <div className="grid grid-cols-2 gap-2">
                <ContextButton active={!isExisting} onClick={() => changeContext("standalone")}>
                  Standalone
                </ContextButton>
                <ContextButton active={isExisting} onClick={() => changeContext("existing")}>
                  Existing project
                </ContextButton>
              </div>
              <div className="mt-2 flex min-h-[42px] items-center justify-between rounded-lg border border-line bg-canvas px-3 text-sm font-medium">
                <span>{contextCopy}</span>
                <ChevronDown size={15} className="text-slate" />
              </div>
            </fieldset>
            <label className="block text-xs font-semibold text-slate" htmlFor="description">
              Goal, mandatory features and constraints
            </label>
            <textarea
              id="description"
              className="min-h-[140px] w-full resize-y rounded-lg border border-line bg-white p-3 text-sm leading-[1.35] text-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/15"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              aria-invalid={attempted && description.trim().length < 20}
            />
            {attempted && description.trim().length < 20 && (
              <p className="text-xs font-medium text-red-600">
                Describe the project in at least 20 characters.
              </p>
            )}
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <Field label="Available effort">
                <div className="flex items-center rounded-lg border border-line bg-canvas px-2.5">
                  <input
                    className="h-10 min-w-0 flex-1 bg-transparent text-sm font-medium outline-none"
                    type="number"
                    min="1"
                    max="10000"
                    value={effort}
                    onChange={(event) => setEffort(event.target.value)}
                    aria-label="Available effort in hours"
                  />
                  <span className="text-xs text-slate">hours</span>
                </div>
              </Field>
              <Field label="Independent review">
                <Toggle
                  active={critic}
                  onClick={() => setCritic(!critic)}
                  activeLabel="Critic enabled"
                  inactiveLabel="Critic off"
                />
              </Field>
              <Field label="Clarification">
                <Toggle
                  active={clarification}
                  onClick={() => setClarification(!clarification)}
                  activeLabel="Interactive"
                  inactiveLabel={isExisting ? "Unavailable" : "Off"}
                  disabled={isExisting}
                />
              </Field>
              <Field label="Evidence capture">
                <select
                  className="h-10 w-full rounded-lg border border-line bg-canvas px-2.5 text-[13px] font-medium outline-none focus:border-brand"
                  value={captureMode}
                  onChange={(event) => setCaptureMode(event.target.value as CaptureMode)}
                >
                  <option>Detailed</option>
                  <option>Metadata only</option>
                </select>
              </Field>
            </div>
            {attempted &&
              (!Number.isFinite(effortNumber) || effortNumber <= 0 || effortNumber > 10000) && (
                <p className="text-xs font-medium text-red-600">
                  Enter an effort between 1 and 10,000 hours.
                </p>
              )}
            <div className="rounded-lg bg-brand-soft p-3 text-xs">
              <p className="font-semibold text-brand">
                {isExisting ? "Selected project continuation" : "Standalone planning context"}
              </p>
              <p className="mt-1 text-slate">
                {isExisting
                  ? "The latest accepted revision is used. Existing requirements and architecture are preserved, and interactive clarification is disabled."
                  : "This run is independent. Interactive clarification can be enabled before generation."}
              </p>
            </div>
            <Button className="w-full" type="submit" disabled={submitting}>
              {submitting ? <Spinner label="Preparing preview request" /> : "Prepare preview request"}
            </Button>
          </form>
        </Card>
      <Dialog open={submitted} title="Preview request prepared" onClose={() => setSubmitted(false)}>
        <p className="text-sm leading-6 text-slate">
          This frontend preview validated the request but did not call an AI provider, create a
          plan, or save a project revision. The FastAPI integration can replace the typed preview
          service later.
        </p>
        <Button className="mt-4 w-full" onClick={() => setSubmitted(false)}>
          Return to request
        </Button>
      </Dialog>
    </div>
  );
}

function ContextButton({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: string;
}) {
  return (
    <button
      type="button"
      className={`h-9 rounded-lg border text-xs font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-focus ${
        active ? "border-brand bg-brand-soft text-brand" : "border-line bg-white text-slate"
      }`}
      onClick={onClick}
      aria-pressed={active}
    >
      {children}
    </button>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-[11px] font-semibold text-slate">{label}</span>
      {children}
    </label>
  );
}

function Toggle({
  active,
  onClick,
  activeLabel,
  inactiveLabel,
  disabled = false,
}: {
  active: boolean;
  onClick: () => void;
  activeLabel: string;
  inactiveLabel: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      className={`flex h-10 w-full items-center rounded-lg border border-line px-2.5 text-left text-[13px] font-medium disabled:cursor-not-allowed disabled:opacity-55 ${
        active ? "bg-teal-soft text-teal" : "bg-canvas text-ink"
      }`}
      onClick={onClick}
      disabled={disabled}
      aria-pressed={active}
    >
      {active && <Check size={14} className="mr-1" />}
      {active ? activeLabel : inactiveLabel}
    </button>
  );
}

