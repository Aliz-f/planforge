import type {
  AgentMessageRecord,
  CandidateChange,
  CandidateVersion,
  ExecutionBudgetRecord,
  ExecutionEvent,
  KnowledgeSource,
  RunIdentity,
  ToolExecution,
} from "@/preview/types/execution";

export const previewRun: RunIdentity = {
  projectId: "task-manager-api",
  projectName: "Task Manager API",
  runId: "042",
  revision: 2,
  state: "completed",
  historical: true,
  captureMode: "detailed",
  startedAt: "2025-02-14T10:00:00Z",
  finishedAt: "2025-02-14T10:00:36.100Z",
};

export const previewLiveRun: RunIdentity = {
  ...previewRun,
  runId: "preview-live",
  revision: 1,
  state: "running",
  historical: false,
  finishedAt: undefined,
};

export const previewQueuedRun: RunIdentity = {
  ...previewLiveRun,
  state: "queued",
};

export const previewClarificationRun: RunIdentity = {
  ...previewLiveRun,
  state: "waiting_for_clarification",
};

export const previewFailedRun: RunIdentity = {
  ...previewLiveRun,
  state: "failed",
};

export const previewCancelledRun: RunIdentity = {
  ...previewLiveRun,
  state: "cancelled",
};

export const previewTimedOutRun: RunIdentity = {
  ...previewLiveRun,
  state: "timed_out",
};

export const previewMetadataOnlyRun: RunIdentity = {
  ...previewRun,
  runId: "041",
  state: "failed",
  captureMode: "metadata_only",
};

export const previewEvents: ExecutionEvent[] = [
  {
    id: "evt-05",
    sequence: 5,
    elapsedSeconds: 0.1,
    actor: "Supervisor",
    category: "agent",
    action: "Agent started",
    state: "started",
    spanId: "supervisor",
  },
  {
    id: "evt-10",
    sequence: 10,
    elapsedSeconds: 4,
    actor: "Supervisor",
    category: "tool",
    action: "consult_architect",
    state: "dispatched",
    parentSpanId: "supervisor",
    spanId: "consult_architect",
  },
  {
    id: "evt-12",
    sequence: 12,
    elapsedSeconds: 4.1,
    actor: "Architect",
    category: "agent",
    action: "Agent started",
    state: "started",
    parentSpanId: "consult_architect",
    spanId: "architect",
  },
  {
    id: "evt-17",
    sequence: 17,
    elapsedSeconds: 8,
    actor: "Architect",
    category: "tool",
    action: "search_knowledge",
    state: "returned",
    parentSpanId: "architect",
    spanId: "search_knowledge",
    artifactIds: ["SRC-01", "SRC-02"],
    detail: "Two source records returned; citations retained.",
  },
  {
    id: "evt-26",
    sequence: 26,
    elapsedSeconds: 15,
    actor: "Architect",
    category: "artifact",
    action: "Architecture returned",
    state: "accepted",
    parentSpanId: "consult_architect",
    artifactIds: ["architecture-01"],
  },
  {
    id: "evt-33",
    sequence: 33,
    elapsedSeconds: 20,
    actor: "Supervisor",
    category: "tool",
    action: "consult_planner",
    state: "dispatched",
    parentSpanId: "supervisor",
    spanId: "consult_planner",
  },
  {
    id: "evt-35",
    sequence: 35,
    elapsedSeconds: 20.1,
    actor: "Planner",
    category: "agent",
    action: "Agent started",
    state: "started",
    parentSpanId: "consult_planner",
  },
  {
    id: "evt-40",
    sequence: 40,
    elapsedSeconds: 25.1,
    actor: "Planner",
    category: "tool",
    action: "check_candidate",
    state: "returned",
    parentSpanId: "consult_planner",
    spanId: "check_candidate",
    artifactIds: ["candidate-b"],
    detail: "Validation passed · 31 h of 40 h · no structural errors.",
  },
  {
    id: "evt-46",
    sequence: 46,
    elapsedSeconds: 28.2,
    actor: "Planner",
    category: "artifact",
    action: "Candidate B published",
    state: "accepted",
    parentSpanId: "consult_planner",
    artifactIds: ["candidate-b"],
  },
  {
    id: "evt-60",
    sequence: 60,
    elapsedSeconds: 33,
    actor: "Supervisor",
    category: "tool",
    action: "consult_critic",
    state: "dispatched",
    parentSpanId: "supervisor",
    spanId: "consult_critic",
  },
  {
    id: "evt-72",
    sequence: 72,
    elapsedSeconds: 35,
    actor: "Critic",
    category: "artifact",
    action: "Review of candidate B",
    state: "approved",
    parentSpanId: "consult_critic",
    artifactIds: ["candidate-b", "review-72"],
    detail: "Approval applies to the exact candidate B artifact.",
  },
  {
    id: "evt-80",
    sequence: 80,
    elapsedSeconds: 36,
    actor: "Application",
    category: "system",
    action: "Final plan result",
    state: "accepted",
    artifactIds: ["candidate-b", "plan-result"],
  },
];

export const previewMessages: AgentMessageRecord[] = [
  {
    id: "msg-33",
    sequence: 33,
    elapsedSeconds: 20,
    sender: "Supervisor",
    recipient: "Project Planner",
    category: "delegation",
    content:
      "Create a feasible task plan for the selected modular monolith. Preserve all mandatory requirements, use a 40-hour capacity, and include acceptance criteria.",
    parentSpanId: "consult_planner",
    relatedEventIds: ["evt-33"],
    relatedArtifactIds: [],
  },
  {
    id: "msg-40",
    sequence: 40,
    elapsedSeconds: 25.1,
    sender: "Project Planner",
    recipient: "Validation tool",
    category: "artifact",
    content:
      "Submit candidate B for structural checks. Six tasks; total estimated effort 31 hours.",
    parentSpanId: "consult_planner",
    relatedEventIds: ["evt-40"],
    relatedArtifactIds: ["candidate-b"],
  },
  {
    id: "msg-41",
    sequence: 41,
    elapsedSeconds: 25.2,
    sender: "Validation tool",
    recipient: "Project Planner",
    category: "tool_result",
    content:
      "Candidate B is valid. All mandatory requirements are mapped. Total effort: 31 hours. Errors: none.",
    parentSpanId: "check_candidate",
    relatedEventIds: ["evt-40"],
    relatedArtifactIds: ["candidate-b"],
  },
  {
    id: "msg-46",
    sequence: 46,
    elapsedSeconds: 32,
    sender: "Project Planner",
    recipient: "Supervisor",
    category: "artifact",
    content:
      "Candidate B is published with the validated task list. The original architecture is unchanged. Integration tests now include persistence verification.",
    parentSpanId: "consult_planner",
    relatedEventIds: ["evt-46"],
    relatedArtifactIds: ["candidate-b"],
  },
];

export const previewTools: ToolExecution[] = [
  {
    id: "tool-10",
    name: "consult_architect",
    actor: "Supervisor",
    state: "returned",
    durationSeconds: 11,
    requestedSequence: 10,
    returnedSequence: 26,
    arguments: { project: "Task Manager API", constraints: "40 hour capacity" },
    result: { artifact: "architecture-01", status: "returned" },
    eventIds: ["evt-10", "evt-26"],
  },
  {
    id: "tool-17",
    name: "search_knowledge",
    actor: "Architect",
    state: "returned",
    durationSeconds: 2,
    requestedSequence: 15,
    returnedSequence: 17,
    arguments: { query: "modular monolith persistence architecture" },
    result: { sourceCount: 2, sourceIds: ["SRC-01", "SRC-02"] },
    eventIds: ["evt-17"],
  },
  {
    id: "tool-33",
    name: "consult_planner",
    actor: "Supervisor",
    state: "returned",
    durationSeconds: 12,
    requestedSequence: 33,
    returnedSequence: 46,
    arguments: { capacityHours: 40, architecture: "modular monolith" },
    result: { artifact: "candidate-b" },
    eventIds: ["evt-33", "evt-46"],
  },
  {
    id: "tool-40",
    name: "check_candidate",
    actor: "Planner",
    state: "returned",
    durationSeconds: 0.1,
    requestedSequence: 39,
    returnedSequence: 40,
    arguments: { candidate: "candidate-b", capacityHours: 40 },
    result: { valid: true, effortHours: 31, errors: [] },
    validation: "Passed · no structural errors",
    eventIds: ["evt-40"],
  },
  {
    id: "tool-60",
    name: "consult_critic",
    actor: "Supervisor",
    state: "returned",
    durationSeconds: 2,
    requestedSequence: 60,
    returnedSequence: 72,
    arguments: { candidateArtifactId: "candidate-b" },
    result: { verdict: "approved", reviewedArtifactId: "candidate-b" },
    eventIds: ["evt-60", "evt-72"],
  },
];

export const previewSources: KnowledgeSource[] = [
  {
    id: "SRC-01",
    query: "modular monolith persistence architecture",
    title: "Architecture guidance",
    chunkId: "architecture-guidance#04",
    score: 0.72,
    excerpt:
      "Modular boundaries can keep a small application maintainable without network overhead.",
    citation: "Selected architecture component",
    provenance: "Preview knowledge index · retained tool return",
  },
  {
    id: "SRC-02",
    query: "modular monolith persistence architecture",
    title: "Persistence patterns",
    chunkId: "persistence-patterns#11",
    score: 0.63,
    excerpt: "A local relational store supports transactional persistence for small applications.",
    citation: "Selected architecture component",
    provenance: "Preview knowledge index · retained tool return",
  },
];

export const previewCandidates: CandidateVersion[] = [
  {
    id: "candidate-a",
    label: "Candidate A",
    status: "draft",
    effortHours: 32,
    taskCount: 6,
    architecture: "Modular monolith",
  },
  {
    id: "candidate-b",
    label: "Candidate B",
    status: "accepted",
    effortHours: 31,
    taskCount: 6,
    architecture: "Modular monolith",
  },
];

export const previewCandidateChanges: CandidateChange[] = [
  { field: "T6.estimated_hours", before: "6 hours", after: "5 hours", kind: "modified" },
  {
    field: "T6.acceptance_criteria",
    before: "Verify end-to-end task creation",
    after: "Verify end-to-end task creation and persistence",
    kind: "modified",
  },
];

export const previewBudgets: ExecutionBudgetRecord[] = [
  { label: "Native tool calls", consumed: 5, configured: 16 },
  { label: "Model turns", consumed: 9, configured: 40 },
  { label: "Transport attempts", consumed: 9, configured: 42 },
];

export const previewTokenSeries = [
  { turn: "#1", input: 2600, output: 510 },
  { turn: "#2", input: 3300, output: 620 },
  { turn: "#3", input: 2800, output: 420 },
  { turn: "#4", input: 4100, output: 850 },
  { turn: "#5", input: 2900, output: 530 },
  { turn: "#6", input: 3500, output: 760 },
  { turn: "#7", input: 3100, output: 550 },
  { turn: "#8", input: 3150, output: 670 },
  { turn: "#9", input: 2800, output: 749 },
];
