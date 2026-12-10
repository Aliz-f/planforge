export type RunState =
  | "queued"
  | "running"
  | "waiting_for_clarification"
  | "cancellation_requested"
  | "completed"
  | "failed"
  | "cancelled"
  | "timed_out";

export type EvidenceState =
  | "requested"
  | "admitted"
  | "dispatched"
  | "started"
  | "returned"
  | "accepted"
  | "approved"
  | "redacted"
  | "metadata_only";

export interface RunIdentity {
  projectId: string;
  projectName: string;
  runId: string;
  revision: number;
  state: RunState;
  historical: boolean;
  captureMode: "detailed" | "metadata_only";
  startedAt: string;
  finishedAt?: string;
}

export interface ExecutionEvent {
  id: string;
  sequence: number;
  elapsedSeconds: number;
  actor: string;
  category: "agent" | "tool" | "message" | "artifact" | "system";
  action: string;
  state: EvidenceState;
  parentSpanId?: string;
  spanId?: string;
  artifactIds?: string[];
  detail?: string;
  omissionReason?: string;
}

export interface AgentMessageRecord {
  id: string;
  sequence: number;
  elapsedSeconds: number;
  sender: string;
  recipient?: string;
  category: "delegation" | "artifact" | "tool_result" | "clarification";
  content?: string;
  parentSpanId?: string;
  relatedEventIds: string[];
  relatedArtifactIds: string[];
  omissionReason?: string;
}

export interface ToolExecution {
  id: string;
  name: string;
  actor: string;
  state: EvidenceState;
  durationSeconds?: number;
  requestedSequence: number;
  returnedSequence?: number;
  arguments?: Record<string, unknown>;
  result?: Record<string, unknown>;
  validation?: string;
  error?: string;
  eventIds: string[];
}

export interface KnowledgeSource {
  id: string;
  query: string;
  title: string;
  chunkId: string;
  score?: number;
  excerpt?: string;
  citation?: string;
  provenance: string;
  redacted?: boolean;
}

export interface CandidateVersion {
  id: string;
  label: string;
  status: "draft" | "validated" | "accepted";
  effortHours: number;
  taskCount: number;
  architecture: string;
}

export interface CandidateChange {
  field: string;
  before?: string;
  after?: string;
  kind: "added" | "removed" | "modified";
}

export interface RunMetric {
  label: string;
  value?: number;
  display?: string;
  coverage?: string;
}

export interface ExecutionBudgetRecord {
  label: string;
  consumed?: number;
  configured?: number;
}

export interface EventPage {
  items: ExecutionEvent[];
  afterSequence?: number;
  nextCursor?: string;
  hasMore: boolean;
  duplicateSequences: number[];
}

export interface LiveSubscriptionOptions {
  afterSequence?: number;
  onEvent: (event: ExecutionEvent) => void;
  onConnectionState: (state: "connected" | "reconnecting" | "disconnected") => void;
}

export interface LiveSubscription {
  close(): void;
}

export interface ClarificationAnswer {
  questionId: string;
  answer: string;
}

export interface JournalExportRequest {
  format: "json" | "jsonl" | "summary";
}

export interface JournalExportResult {
  status: "ready" | "unavailable";
  downloadUrl?: string;
  reason?: string;
}
