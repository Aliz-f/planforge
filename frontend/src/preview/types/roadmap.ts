export type RoadmapProvenanceKind = "live_result" | "recorded_result" | "saved_revision";
export type RoadmapAvailability =
  | "loading"
  | "complete"
  | "incomplete"
  | "unavailable"
  | "missing"
  | "expired"
  | "error";
export type RequirementPriority = "mandatory" | "recommended" | "optional";
export type TaskPriority = RequirementPriority | "deferred";

export interface PlanProvenanceRecord {
  kind: RoadmapProvenanceKind;
  availability: RoadmapAvailability;
  projectId: string;
  projectName: string;
  revision?: number;
  baseRevision?: number;
  runId?: string;
  candidateId?: string;
  accepted: boolean;
  saveEligible: boolean;
  readOnly: boolean;
}

export interface RoadmapTask {
  id: string;
  title: string;
  description: string;
  priority: TaskPriority;
  effortHours: number;
  dependencyIds: string[];
  requirementIds: string[];
  acceptanceCriteria: string[];
  critical: boolean;
  parallelGroup: number;
  scheduledStartHour: number;
  scheduledFinishHour: number;
}

export interface RoadmapRequirement {
  id: string;
  title: string;
  description: string;
  priority: RequirementPriority;
  taskIds: string[];
  deferred: boolean;
  scopeReason?: string;
}

export interface ArchitectureComponent {
  id: string;
  name: string;
  responsibility: string;
  requirementIds: string[];
  kind: "component" | "technology";
}

export interface ArchitectureAlternativeRecord {
  id: string;
  name: string;
  advantage: string;
  tradeoff: string;
  reasonNotSelected: string;
}

export interface ArchitectureRecord {
  pattern: string;
  rationale: string;
  boundary: string;
  components: ArchitectureComponent[];
  relationships: { source: string; target: string; label?: string }[];
  technologies: string[];
  alternatives: ArchitectureAlternativeRecord[];
  tradeoffs: string[];
  decisions: string[];
  assumptions: string[];
  citationIds: string[];
}

export interface RiskRecord {
  id: string;
  category: string;
  description: string;
  likelihood: "low" | "medium" | "high";
  impact: "low" | "medium" | "high";
  relatedRequirementIds: string[];
  relatedTaskIds: string[];
  evidence: string;
  assumption?: string;
  mitigation: string;
}

export interface ValidationRecord {
  id: string;
  category: "structure" | "capacity" | "dependencies" | "coverage";
  status: "passed" | "warning" | "failed" | "unavailable";
  finding: string;
  eventId?: string;
}

export interface CriticReviewRecord {
  requested: boolean;
  status: "not_requested" | "pending" | "approved" | "rejected" | "incomplete" | "unavailable";
  reviewedCandidateId?: string;
  verdict?: string;
  feedback?: string;
  eventIds: string[];
}

export interface RoadmapPlan {
  provenance: PlanProvenanceRecord;
  capacityHours: number;
  estimatedEffortHours: number;
  idealParallelHours: number;
  tasks: RoadmapTask[];
  requirements: RoadmapRequirement[];
  architecture: ArchitectureRecord;
  risks: RiskRecord[];
  validations: ValidationRecord[];
  criticReview: CriticReviewRecord;
}

export interface ProjectRevisionSummary {
  projectId: string;
  revision: number;
  current: boolean;
  acceptedRunId: string;
  effortHours: number;
  requirementCount: number;
  taskCount: number;
  architecturePattern: string;
  technologies: string[];
}

export interface RevisionDifference {
  stableId: string;
  field: string;
  before?: string;
  after?: string;
  change: "added" | "removed" | "modified" | "unchanged";
}

export type SaveOperationState =
  | "idle"
  | "pending"
  | "committed"
  | "rejected"
  | "cancelled"
  | "conflict"
  | "error"
  | "unknown_outcome";

export interface ProjectSaveRequest {
  projectId: string;
  expectedRevision: number;
  runId: string;
  candidateId: string;
  consent: true;
}

export interface ProjectSaveResult {
  operationId: string;
  state: SaveOperationState;
  committedRevision?: number;
  message?: string;
}

export interface PlanExportRequest {
  projectId: string;
  source: { kind: RoadmapProvenanceKind; revision?: number; runId?: string; candidateId?: string };
  format: "markdown" | "json" | "csv";
}

export interface PlanExportResult {
  status: "ready" | "unavailable";
  downloadUrl?: string;
  reason?: string;
}
