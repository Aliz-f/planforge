// GENERATED from docs/openapi.json. Do not edit; run node scripts/generate-api.mjs.

export type Accepted = { "accepted"?: true; "run_id": string; };
export type Answer = { "answers": Array<string>; "submission_id": string; };
export type ApiError = { "error": { "code": string; "message": string; }; };
export type Architecture = { "alternatives": Array<ArchitectureAlternative>; "components": Array<Component>; "pattern": string; "rationale": string; "source_ids": Array<string>; "stack": Array<string>; "tradeoffs": Array<string>; };
export type ArchitectureAlternative = { "advantages": string; "disadvantages": string; "pattern": string; "reason_not_selected": string; };
export type Artifact = { "artifact_id": string; "kind": string; "omissions": number; "payload": unknown; "redactions": number; "run_id": string; "schema_version": number; "seq": number; "validation_status": string; };
export type Component = { "id": string; "name": string; "requirement_ids": Array<string>; "responsibility": string; };
export type Consent = { "approved": true; };
export type Control = { "session_state": string; "updated_at": string; };
export type CreateProject = { "capture_mode"?: "detailed" | "metadata" | null; "name": string; "project_id": string; };
export type CriticFinding = { "issue": string; "recommendation": string; "requirement_ids": Array<string>; "severity": "major" | "minor"; "task_ids": Array<string>; };
export type CriticReview = { "findings": Array<CriticFinding>; "summary": string; "verdict": "approve" | "revise"; };
export type DeferredRequirement = { "reason": string; "requirement_id": string; };
export type Delete = { "confirmation": string; };
export type EventPage = { "artifacts": Array<Artifact>; "control": Control | null; "cursor": number; "events": Array<JournalEvent>; "more": boolean; "run": RunRecord; "status": PageStatus; };
export type HTTPValidationError = { "detail"?: Array<ValidationError>; };
export type Health = { "ready": boolean; };
export type JournalDelete = { "deleted": boolean; "operation": "delete"; "run_id": string; };
export type JournalEvent = { "actor": string; "elapsed_ms": number; "kind": string; "omissions": number; "parent_span_id": string | null; "payload": unknown; "redactions": number; "run_id": string; "schema_version": number; "seq": number; "span_id": string | null; "status": string; "timestamp_utc": string; };
export type JournalPurge = { "operation": "purge"; "removed": number; };
export type PageStatus = { "control": Control | null; "live_pending": boolean; "operation_settlement_unknown": boolean; "state": string; "successor_run_id": string | null; "workspace_idle": boolean; };
export type ParallelStartGroup = { "start_hours": number; "task_ids": Array<string>; };
export type PlanResult = { "architecture": Architecture | null; "assumptions": Array<string>; "base_revision"?: number; "clarification_questions": Array<string>; "clarification_rounds": number; "critic_requested": boolean; "critic_review": CriticReview | null; "decisions": Array<string>; "deferred_requirements": Array<DeferredRequirement>; "knowledge_sources"?: Array<RetrievedChunk>; "markdown": string; "next_action": string; "persistence"?: { [key: string]: unknown; }; "planning_analysis": PlanningAnalysis | null; "project_id": string | null; "reason": string; "requirements": Array<Requirement>; "risk_register": Array<RiskEntry>; "scope_optimization": ScopeOptimization | null; "status": "complete" | "incomplete" | "infeasible" | "error"; "tasks": Array<Task>; "trace": Array<TraceEvent>; "validation": ValidationResult; };
export type PlanningAnalysis = { "critical_path": Array<string>; "critical_path_count": number; "critical_task_ids": Array<string>; "ideal_parallel_hours": number; "parallel_start_groups": Array<ParallelStartGroup>; "remaining_capacity_hours": number; "task_schedule": Array<TaskSchedule>; "total_effort_hours": number; };
export type ProjectDetails = { "architecture": Architecture | null; "assumptions": Array<string>; "capacity_hours": number | number | null; "decisions": Array<string>; "deferred_requirements": Array<DeferredRequirement>; "id": string; "knowledge_sources": Array<RetrievedChunk>; "name": string; "requirements": Array<Requirement>; "revision": number; "run_id": string | null; "tasks": Array<Task>; "updated_at": string; };
export type ProjectOperation = { "error_code": string | null; "journal_run_id": string; "journal_status": string; "operation": "create_project" | "save_project_plan"; "project_id": string; "reconciled": boolean; "revision": number | null; "stage": string; "status": "committed" | "rejected" | "unknown" | "cancelled" | "error" | "not_authorized"; "write_attempted": boolean; };
export type ProjectSummary = { "id": string; "name": string; "revision": number; "run_id": string | null; "updated_at": string; };
export type Purge = { "confirmation": "PURGE"; };
export type RecordedResult = { "artifact": Artifact; "provenance": "recorded"; "run": RunRecord; };
export type Requirement = { "description": string; "id": string; "priority": "must" | "should" | "could"; };
export type RetrievedChunk = { "id": string; "score": number; "source": string; "text": string; };
export type RiskEntry = { "assumption": string; "category": "delivery" | "security" | "technical" | "quality" | "scope"; "description": string; "evidence": string; "id": string; "impact": "low" | "medium" | "high"; "likelihood": "low" | "medium" | "high"; "mitigation": string; "requirement_ids": Array<string>; "task_ids": Array<string>; };
export type RunDetails = { "control": Control | null; "elapsed_ms": number | null; "live_pending": boolean; "operation_settlement_unknown": boolean; "result": PlanResult | null; "run": RunRecord; "save_available": boolean; "successor_run_id": string | null; "workspace_idle": boolean; };
export type RunRecord = { "attempt": number; "capture_mode": string; "created_at": string; "ended_at": string | null; "journal_status": string; "outcome": string | null; "parent_run_id": string | null; "project_id": string | null; "run_id": string; "schema_version": number; "session_id": string; "settings_snapshot": { [key: string]: unknown; }; "started_at": string | null; "state": string; "summary": { [key: string]: unknown; } | null; "used_bytes": number; };
export type RunSummary = { "capture_mode": string; "created_at": string; "elapsed_ms": number | null; "operation": string | null; "outcome": string | null; "parent_run_id": string | null; "project_id": string | null; "run_id": string; "state": string; };
export type ScopeOptimization = { "final_effort_hours": number; "newly_deferred_requirement_ids": Array<string>; "original_effort_hours": number; "protected_effort_hours": number; "removed_task_ids": Array<string>; "status": "reduced" | "blocked"; };
export type Start = { "capacity_hours": number; "capture_mode"?: "detailed" | "metadata" | null; "critic_enabled"?: boolean; "interactive"?: boolean; "project_id"?: string | null; "request": string; "submission_id": string; };
export type Task = { "acceptance_criteria": Array<string>; "depends_on": Array<string>; "estimated_hours": number | number; "id": string; "priority": "must" | "should" | "could"; "requirement_ids": Array<string>; "title": string; };
export type TaskSchedule = { "critical": boolean; "earliest_finish_hours": number; "earliest_start_hours": number; "latest_finish_hours": number; "latest_start_hours": number; "slack_hours": number; "task_id": string; };
export type TraceEvent = { "agent": string; "duration_ms": number; "event": "agent_start" | "agent_end" | "tool_start" | "tool_end" | "limit"; "status": "started" | "ok" | "error" | "blocked"; "tool_name": string | null; };
export type ValidationError = { "ctx"?: { [key: string]: unknown; }; "input"?: unknown; "loc": Array<string | number>; "msg": string; "type": string; };
export type ValidationResult = { "capacity_hours": number | number | null; "errors": Array<string>; "total_hours": number | number | null; "valid": boolean; };
export type WorkspaceLimits = { "capture_mode": "detailed" | "metadata"; "max_clarification_answer_chars": number; "max_clarification_questions": number; "max_clarification_rounds": number; "max_input_chars": number; "max_model_turns": number; "max_queued_runs": number; "max_revisions": number; "max_tool_calls": number; "run_timeout_seconds": number; };
export type WorkspaceStatus = { "credential_configured": boolean; "csrf_token": string; "idle": boolean; "journal": { [key: string]: number; }; "limits": WorkspaceLimits; "provider_ready": boolean; };

export type Operations = {
  "POST /api/v1/journal/purge": { path: Record<string, never>; query: Record<string, never>; body: Purge; response: JournalPurge };
  "POST /api/v1/journal/{run_id}/delete": { path: { "run_id": string; }; query: Record<string, never>; body: Delete; response: JournalDelete };
  "GET /api/v1/projects": { path: Record<string, never>; query: { "limit"?: number; "after_id"?: string | null; }; body: never; response: Array<ProjectSummary> };
  "POST /api/v1/projects": { path: Record<string, never>; query: Record<string, never>; body: CreateProject; response: ProjectOperation };
  "GET /api/v1/projects/{project_id}": { path: { "project_id": string; }; query: Record<string, never>; body: never; response: ProjectDetails };
  "GET /api/v1/projects/{project_id}/revisions/{revision}": { path: { "project_id": string; "revision": number; }; query: Record<string, never>; body: never; response: ProjectDetails };
  "GET /api/v1/runs": { path: Record<string, never>; query: { "limit"?: number; "before_id"?: string | null; "project_id"?: string | null; }; body: never; response: Array<RunSummary> };
  "POST /api/v1/runs": { path: Record<string, never>; query: Record<string, never>; body: Start; response: Accepted };
  "GET /api/v1/runs/{run_id}": { path: { "run_id": string; }; query: Record<string, never>; body: never; response: RunDetails };
  "POST /api/v1/runs/{run_id}/answer": { path: { "run_id": string; }; query: Record<string, never>; body: Answer; response: Accepted };
  "POST /api/v1/runs/{run_id}/cancel": { path: { "run_id": string; }; query: Record<string, never>; body: Consent; response: RunDetails };
  "GET /api/v1/runs/{run_id}/events": { path: { "run_id": string; }; query: { "after_seq"?: number; }; body: never; response: EventPage };
  "GET /api/v1/runs/{run_id}/export": { path: { "run_id": string; }; query: { "format"?: "json" | "jsonl" | "summary"; }; body: never; response: Blob };
  "GET /api/v1/runs/{run_id}/recorded-result": { path: { "run_id": string; }; query: Record<string, never>; body: never; response: RecordedResult };
  "POST /api/v1/runs/{run_id}/retry": { path: { "run_id": string; }; query: Record<string, never>; body: Start; response: Accepted };
  "POST /api/v1/runs/{run_id}/save": { path: { "run_id": string; }; query: Record<string, never>; body: Consent; response: ProjectOperation };
  "GET /api/v1/runs/{run_id}/stream": { path: { "run_id": string; }; query: { "after_seq"?: number; }; body: never; response: ReadableStream<Uint8Array> };
  "GET /api/v1/workspace": { path: Record<string, never>; query: Record<string, never>; body: never; response: WorkspaceStatus };
  "GET /health": { path: Record<string, never>; query: Record<string, never>; body: never; response: Health };
};
export type OperationKey = keyof Operations;

export const schemas = {
  "Accepted": {
    "type": "object",
    "required": [
      "run_id"
    ],
    "properties": {
      "accepted": {
        "type": "boolean",
        "const": true
      },
      "run_id": {
        "type": "string",
        "pattern": "^[A-Za-z0-9_-]{1,64}$"
      }
    }
  },
  "Answer": {
    "type": "object",
    "required": [
      "answers",
      "submission_id"
    ],
    "properties": {
      "answers": {
        "type": "array",
        "minItems": 1,
        "maxItems": 3,
        "items": {
          "type": "string",
          "minLength": 1,
          "maxLength": 1000
        }
      },
      "submission_id": {
        "type": "string",
        "pattern": "^[0-9a-f]{32}$"
      }
    },
    "additionalProperties": false
  },
  "ApiError": {
    "type": "object",
    "required": [
      "error"
    ],
    "properties": {
      "error": {
        "type": "object",
        "required": [
          "code",
          "message"
        ],
        "properties": {
          "code": {
            "type": "string"
          },
          "message": {
            "type": "string"
          }
        }
      }
    }
  },
  "Architecture": {
    "type": "object",
    "required": [
      "pattern",
      "components",
      "stack",
      "rationale",
      "tradeoffs",
      "source_ids",
      "alternatives"
    ],
    "properties": {
      "alternatives": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/ArchitectureAlternative"
        }
      },
      "components": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Component"
        }
      },
      "pattern": {
        "type": "string"
      },
      "rationale": {
        "type": "string"
      },
      "source_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "stack": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "tradeoffs": {
        "type": "array",
        "items": {
          "type": "string"
        }
      }
    }
  },
  "ArchitectureAlternative": {
    "type": "object",
    "required": [
      "pattern",
      "advantages",
      "disadvantages",
      "reason_not_selected"
    ],
    "properties": {
      "advantages": {
        "type": "string"
      },
      "disadvantages": {
        "type": "string"
      },
      "pattern": {
        "type": "string"
      },
      "reason_not_selected": {
        "type": "string"
      }
    }
  },
  "Artifact": {
    "type": "object",
    "required": [
      "schema_version",
      "run_id",
      "artifact_id",
      "seq",
      "kind",
      "validation_status",
      "payload",
      "redactions",
      "omissions"
    ],
    "properties": {
      "artifact_id": {
        "type": "string"
      },
      "kind": {
        "type": "string"
      },
      "omissions": {
        "type": "integer"
      },
      "payload": {},
      "redactions": {
        "type": "integer"
      },
      "run_id": {
        "type": "string"
      },
      "schema_version": {
        "type": "integer"
      },
      "seq": {
        "type": "integer"
      },
      "validation_status": {
        "type": "string"
      }
    }
  },
  "Component": {
    "type": "object",
    "required": [
      "id",
      "name",
      "responsibility",
      "requirement_ids"
    ],
    "properties": {
      "id": {
        "type": "string"
      },
      "name": {
        "type": "string"
      },
      "requirement_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "responsibility": {
        "type": "string"
      }
    }
  },
  "Consent": {
    "type": "object",
    "required": [
      "approved"
    ],
    "properties": {
      "approved": {
        "type": "boolean",
        "const": true
      }
    },
    "additionalProperties": false
  },
  "Control": {
    "type": "object",
    "required": [
      "session_state",
      "updated_at"
    ],
    "properties": {
      "session_state": {
        "type": "string"
      },
      "updated_at": {
        "type": "string"
      }
    }
  },
  "CreateProject": {
    "type": "object",
    "required": [
      "project_id",
      "name"
    ],
    "properties": {
      "capture_mode": {
        "anyOf": [
          {
            "type": "string",
            "enum": [
              "detailed",
              "metadata"
            ]
          },
          {
            "type": "null"
          }
        ]
      },
      "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 200
      },
      "project_id": {
        "type": "string",
        "pattern": "^[A-Za-z0-9_-]{1,64}$"
      }
    },
    "additionalProperties": false
  },
  "CriticFinding": {
    "type": "object",
    "required": [
      "severity",
      "issue",
      "recommendation",
      "task_ids",
      "requirement_ids"
    ],
    "properties": {
      "issue": {
        "type": "string"
      },
      "recommendation": {
        "type": "string"
      },
      "requirement_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "severity": {
        "type": "string",
        "enum": [
          "major",
          "minor"
        ]
      },
      "task_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      }
    }
  },
  "CriticReview": {
    "type": "object",
    "required": [
      "verdict",
      "summary",
      "findings"
    ],
    "properties": {
      "findings": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/CriticFinding"
        }
      },
      "summary": {
        "type": "string"
      },
      "verdict": {
        "type": "string",
        "enum": [
          "approve",
          "revise"
        ]
      }
    }
  },
  "DeferredRequirement": {
    "type": "object",
    "required": [
      "requirement_id",
      "reason"
    ],
    "properties": {
      "reason": {
        "type": "string"
      },
      "requirement_id": {
        "type": "string"
      }
    }
  },
  "Delete": {
    "type": "object",
    "required": [
      "confirmation"
    ],
    "properties": {
      "confirmation": {
        "type": "string",
        "pattern": "^[A-Za-z0-9_-]{1,64}$"
      }
    },
    "additionalProperties": false
  },
  "EventPage": {
    "type": "object",
    "required": [
      "run",
      "control",
      "events",
      "artifacts",
      "cursor",
      "more",
      "status"
    ],
    "properties": {
      "artifacts": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Artifact"
        }
      },
      "control": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/Control"
          },
          {
            "type": "null"
          }
        ]
      },
      "cursor": {
        "type": "integer"
      },
      "events": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/JournalEvent"
        }
      },
      "more": {
        "type": "boolean"
      },
      "run": {
        "$ref": "#/components/schemas/RunRecord"
      },
      "status": {
        "$ref": "#/components/schemas/PageStatus"
      }
    }
  },
  "HTTPValidationError": {
    "type": "object",
    "properties": {
      "detail": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/ValidationError"
        }
      }
    }
  },
  "Health": {
    "type": "object",
    "required": [
      "ready"
    ],
    "properties": {
      "ready": {
        "type": "boolean"
      }
    }
  },
  "JournalDelete": {
    "type": "object",
    "required": [
      "operation",
      "deleted",
      "run_id"
    ],
    "properties": {
      "deleted": {
        "type": "boolean"
      },
      "operation": {
        "type": "string",
        "const": "delete"
      },
      "run_id": {
        "type": "string"
      }
    }
  },
  "JournalEvent": {
    "type": "object",
    "required": [
      "schema_version",
      "run_id",
      "seq",
      "timestamp_utc",
      "elapsed_ms",
      "kind",
      "actor",
      "span_id",
      "parent_span_id",
      "status",
      "payload",
      "redactions",
      "omissions"
    ],
    "properties": {
      "actor": {
        "type": "string"
      },
      "elapsed_ms": {
        "type": "integer"
      },
      "kind": {
        "type": "string"
      },
      "omissions": {
        "type": "integer"
      },
      "parent_span_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "payload": {},
      "redactions": {
        "type": "integer"
      },
      "run_id": {
        "type": "string"
      },
      "schema_version": {
        "type": "integer"
      },
      "seq": {
        "type": "integer"
      },
      "span_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "status": {
        "type": "string"
      },
      "timestamp_utc": {
        "type": "string"
      }
    }
  },
  "JournalPurge": {
    "type": "object",
    "required": [
      "operation",
      "removed"
    ],
    "properties": {
      "operation": {
        "type": "string",
        "const": "purge"
      },
      "removed": {
        "type": "integer"
      }
    }
  },
  "PageStatus": {
    "type": "object",
    "required": [
      "state",
      "control",
      "live_pending",
      "workspace_idle",
      "operation_settlement_unknown",
      "successor_run_id"
    ],
    "properties": {
      "control": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/Control"
          },
          {
            "type": "null"
          }
        ]
      },
      "live_pending": {
        "type": "boolean"
      },
      "operation_settlement_unknown": {
        "type": "boolean"
      },
      "state": {
        "type": "string"
      },
      "successor_run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "workspace_idle": {
        "type": "boolean"
      }
    }
  },
  "ParallelStartGroup": {
    "type": "object",
    "required": [
      "start_hours",
      "task_ids"
    ],
    "properties": {
      "start_hours": {
        "type": "number"
      },
      "task_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      }
    }
  },
  "PlanResult": {
    "type": "object",
    "required": [
      "status",
      "project_id",
      "requirements",
      "assumptions",
      "architecture",
      "tasks",
      "deferred_requirements",
      "decisions",
      "validation",
      "markdown",
      "trace",
      "reason",
      "next_action",
      "clarification_questions",
      "clarification_rounds",
      "planning_analysis",
      "scope_optimization",
      "risk_register",
      "critic_requested",
      "critic_review"
    ],
    "properties": {
      "architecture": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/Architecture"
          },
          {
            "type": "null"
          }
        ]
      },
      "assumptions": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "base_revision": {
        "type": "integer"
      },
      "clarification_questions": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "clarification_rounds": {
        "type": "integer"
      },
      "critic_requested": {
        "type": "boolean"
      },
      "critic_review": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/CriticReview"
          },
          {
            "type": "null"
          }
        ]
      },
      "decisions": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "deferred_requirements": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/DeferredRequirement"
        }
      },
      "knowledge_sources": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/RetrievedChunk"
        }
      },
      "markdown": {
        "type": "string"
      },
      "next_action": {
        "type": "string"
      },
      "persistence": {
        "type": "object",
        "additionalProperties": true
      },
      "planning_analysis": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/PlanningAnalysis"
          },
          {
            "type": "null"
          }
        ]
      },
      "project_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "reason": {
        "type": "string"
      },
      "requirements": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Requirement"
        }
      },
      "risk_register": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/RiskEntry"
        }
      },
      "scope_optimization": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/ScopeOptimization"
          },
          {
            "type": "null"
          }
        ]
      },
      "status": {
        "type": "string",
        "enum": [
          "complete",
          "incomplete",
          "infeasible",
          "error"
        ]
      },
      "tasks": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Task"
        }
      },
      "trace": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/TraceEvent"
        }
      },
      "validation": {
        "$ref": "#/components/schemas/ValidationResult"
      }
    }
  },
  "PlanningAnalysis": {
    "type": "object",
    "required": [
      "total_effort_hours",
      "remaining_capacity_hours",
      "ideal_parallel_hours",
      "critical_path",
      "critical_path_count",
      "critical_task_ids",
      "task_schedule",
      "parallel_start_groups"
    ],
    "properties": {
      "critical_path": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "critical_path_count": {
        "type": "integer"
      },
      "critical_task_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "ideal_parallel_hours": {
        "type": "number"
      },
      "parallel_start_groups": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/ParallelStartGroup"
        }
      },
      "remaining_capacity_hours": {
        "type": "number"
      },
      "task_schedule": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/TaskSchedule"
        }
      },
      "total_effort_hours": {
        "type": "number"
      }
    }
  },
  "ProjectDetails": {
    "type": "object",
    "required": [
      "id",
      "name",
      "revision",
      "updated_at",
      "run_id",
      "requirements",
      "assumptions",
      "architecture",
      "tasks",
      "deferred_requirements",
      "decisions",
      "capacity_hours",
      "knowledge_sources"
    ],
    "properties": {
      "architecture": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/Architecture"
          },
          {
            "type": "null"
          }
        ]
      },
      "assumptions": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "capacity_hours": {
        "anyOf": [
          {
            "type": "number"
          },
          {
            "type": "integer"
          },
          {
            "type": "null"
          }
        ]
      },
      "decisions": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "deferred_requirements": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/DeferredRequirement"
        }
      },
      "id": {
        "type": "string"
      },
      "knowledge_sources": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/RetrievedChunk"
        }
      },
      "name": {
        "type": "string"
      },
      "requirements": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Requirement"
        }
      },
      "revision": {
        "type": "integer"
      },
      "run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "tasks": {
        "type": "array",
        "items": {
          "$ref": "#/components/schemas/Task"
        }
      },
      "updated_at": {
        "type": "string"
      }
    }
  },
  "ProjectOperation": {
    "type": "object",
    "required": [
      "stage",
      "operation",
      "status",
      "revision",
      "error_code",
      "reconciled",
      "write_attempted",
      "project_id",
      "journal_run_id",
      "journal_status"
    ],
    "properties": {
      "error_code": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "journal_run_id": {
        "type": "string"
      },
      "journal_status": {
        "type": "string"
      },
      "operation": {
        "type": "string",
        "enum": [
          "create_project",
          "save_project_plan"
        ]
      },
      "project_id": {
        "type": "string"
      },
      "reconciled": {
        "type": "boolean"
      },
      "revision": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "null"
          }
        ]
      },
      "stage": {
        "type": "string"
      },
      "status": {
        "type": "string",
        "enum": [
          "committed",
          "rejected",
          "unknown",
          "cancelled",
          "error",
          "not_authorized"
        ]
      },
      "write_attempted": {
        "type": "boolean"
      }
    }
  },
  "ProjectSummary": {
    "type": "object",
    "required": [
      "id",
      "name",
      "revision",
      "updated_at",
      "run_id"
    ],
    "properties": {
      "id": {
        "type": "string"
      },
      "name": {
        "type": "string"
      },
      "revision": {
        "type": "integer"
      },
      "run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "updated_at": {
        "type": "string"
      }
    }
  },
  "Purge": {
    "type": "object",
    "required": [
      "confirmation"
    ],
    "properties": {
      "confirmation": {
        "type": "string",
        "const": "PURGE"
      }
    },
    "additionalProperties": false
  },
  "RecordedResult": {
    "type": "object",
    "required": [
      "provenance",
      "run",
      "artifact"
    ],
    "properties": {
      "artifact": {
        "$ref": "#/components/schemas/Artifact"
      },
      "provenance": {
        "type": "string",
        "const": "recorded"
      },
      "run": {
        "$ref": "#/components/schemas/RunRecord"
      }
    }
  },
  "Requirement": {
    "type": "object",
    "required": [
      "id",
      "description",
      "priority"
    ],
    "properties": {
      "description": {
        "type": "string"
      },
      "id": {
        "type": "string"
      },
      "priority": {
        "type": "string",
        "enum": [
          "must",
          "should",
          "could"
        ]
      }
    }
  },
  "RetrievedChunk": {
    "type": "object",
    "required": [
      "id",
      "text",
      "source",
      "score"
    ],
    "properties": {
      "id": {
        "type": "string"
      },
      "score": {
        "type": "number"
      },
      "source": {
        "type": "string"
      },
      "text": {
        "type": "string"
      }
    }
  },
  "RiskEntry": {
    "type": "object",
    "required": [
      "id",
      "category",
      "description",
      "likelihood",
      "impact",
      "evidence",
      "assumption",
      "mitigation",
      "task_ids",
      "requirement_ids"
    ],
    "properties": {
      "assumption": {
        "type": "string"
      },
      "category": {
        "type": "string",
        "enum": [
          "delivery",
          "security",
          "technical",
          "quality",
          "scope"
        ]
      },
      "description": {
        "type": "string"
      },
      "evidence": {
        "type": "string"
      },
      "id": {
        "type": "string"
      },
      "impact": {
        "type": "string",
        "enum": [
          "low",
          "medium",
          "high"
        ]
      },
      "likelihood": {
        "type": "string",
        "enum": [
          "low",
          "medium",
          "high"
        ]
      },
      "mitigation": {
        "type": "string"
      },
      "requirement_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "task_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      }
    }
  },
  "RunDetails": {
    "type": "object",
    "required": [
      "run",
      "control",
      "result",
      "elapsed_ms",
      "live_pending",
      "workspace_idle",
      "save_available",
      "successor_run_id",
      "operation_settlement_unknown"
    ],
    "properties": {
      "control": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/Control"
          },
          {
            "type": "null"
          }
        ]
      },
      "elapsed_ms": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "null"
          }
        ]
      },
      "live_pending": {
        "type": "boolean"
      },
      "operation_settlement_unknown": {
        "type": "boolean"
      },
      "result": {
        "anyOf": [
          {
            "$ref": "#/components/schemas/PlanResult"
          },
          {
            "type": "null"
          }
        ]
      },
      "run": {
        "$ref": "#/components/schemas/RunRecord"
      },
      "save_available": {
        "type": "boolean"
      },
      "successor_run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "workspace_idle": {
        "type": "boolean"
      }
    }
  },
  "RunRecord": {
    "type": "object",
    "required": [
      "schema_version",
      "run_id",
      "session_id",
      "project_id",
      "parent_run_id",
      "attempt",
      "created_at",
      "started_at",
      "ended_at",
      "state",
      "outcome",
      "settings_snapshot",
      "capture_mode",
      "journal_status",
      "summary",
      "used_bytes"
    ],
    "properties": {
      "attempt": {
        "type": "integer"
      },
      "capture_mode": {
        "type": "string"
      },
      "created_at": {
        "type": "string"
      },
      "ended_at": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "journal_status": {
        "type": "string"
      },
      "outcome": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "parent_run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "project_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "run_id": {
        "type": "string"
      },
      "schema_version": {
        "type": "integer"
      },
      "session_id": {
        "type": "string"
      },
      "settings_snapshot": {
        "type": "object",
        "additionalProperties": true
      },
      "started_at": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "state": {
        "type": "string"
      },
      "summary": {
        "anyOf": [
          {
            "type": "object",
            "additionalProperties": true
          },
          {
            "type": "null"
          }
        ]
      },
      "used_bytes": {
        "type": "integer"
      }
    }
  },
  "RunSummary": {
    "type": "object",
    "required": [
      "run_id",
      "state",
      "project_id",
      "parent_run_id",
      "created_at",
      "capture_mode",
      "operation",
      "outcome",
      "elapsed_ms"
    ],
    "properties": {
      "capture_mode": {
        "type": "string"
      },
      "created_at": {
        "type": "string"
      },
      "elapsed_ms": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "null"
          }
        ]
      },
      "operation": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "outcome": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "parent_run_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "project_id": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      },
      "run_id": {
        "type": "string"
      },
      "state": {
        "type": "string"
      }
    }
  },
  "ScopeOptimization": {
    "type": "object",
    "required": [
      "status",
      "original_effort_hours",
      "protected_effort_hours",
      "final_effort_hours",
      "removed_task_ids",
      "newly_deferred_requirement_ids"
    ],
    "properties": {
      "final_effort_hours": {
        "type": "number"
      },
      "newly_deferred_requirement_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "original_effort_hours": {
        "type": "number"
      },
      "protected_effort_hours": {
        "type": "number"
      },
      "removed_task_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "status": {
        "type": "string",
        "enum": [
          "reduced",
          "blocked"
        ]
      }
    }
  },
  "Start": {
    "type": "object",
    "required": [
      "request",
      "capacity_hours",
      "submission_id"
    ],
    "properties": {
      "capacity_hours": {
        "type": "number",
        "exclusiveMinimum": 0
      },
      "capture_mode": {
        "anyOf": [
          {
            "type": "string",
            "enum": [
              "detailed",
              "metadata"
            ]
          },
          {
            "type": "null"
          }
        ]
      },
      "critic_enabled": {
        "type": "boolean"
      },
      "interactive": {
        "type": "boolean"
      },
      "project_id": {
        "anyOf": [
          {
            "type": "string",
            "pattern": "^[A-Za-z0-9_-]{1,64}$"
          },
          {
            "type": "null"
          }
        ]
      },
      "request": {
        "type": "string",
        "minLength": 1,
        "maxLength": 32000
      },
      "submission_id": {
        "type": "string",
        "pattern": "^[0-9a-f]{32}$"
      }
    },
    "additionalProperties": false
  },
  "Task": {
    "type": "object",
    "required": [
      "id",
      "title",
      "estimated_hours",
      "priority",
      "depends_on",
      "requirement_ids",
      "acceptance_criteria"
    ],
    "properties": {
      "acceptance_criteria": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "depends_on": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "estimated_hours": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "number"
          }
        ]
      },
      "id": {
        "type": "string"
      },
      "priority": {
        "type": "string",
        "enum": [
          "must",
          "should",
          "could"
        ]
      },
      "requirement_ids": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "title": {
        "type": "string"
      }
    }
  },
  "TaskSchedule": {
    "type": "object",
    "required": [
      "task_id",
      "earliest_start_hours",
      "earliest_finish_hours",
      "latest_start_hours",
      "latest_finish_hours",
      "slack_hours",
      "critical"
    ],
    "properties": {
      "critical": {
        "type": "boolean"
      },
      "earliest_finish_hours": {
        "type": "number"
      },
      "earliest_start_hours": {
        "type": "number"
      },
      "latest_finish_hours": {
        "type": "number"
      },
      "latest_start_hours": {
        "type": "number"
      },
      "slack_hours": {
        "type": "number"
      },
      "task_id": {
        "type": "string"
      }
    }
  },
  "TraceEvent": {
    "type": "object",
    "required": [
      "agent",
      "event",
      "tool_name",
      "status",
      "duration_ms"
    ],
    "properties": {
      "agent": {
        "type": "string"
      },
      "duration_ms": {
        "type": "integer"
      },
      "event": {
        "type": "string",
        "enum": [
          "agent_start",
          "agent_end",
          "tool_start",
          "tool_end",
          "limit"
        ]
      },
      "status": {
        "type": "string",
        "enum": [
          "started",
          "ok",
          "error",
          "blocked"
        ]
      },
      "tool_name": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ]
      }
    }
  },
  "ValidationError": {
    "type": "object",
    "required": [
      "loc",
      "msg",
      "type"
    ],
    "properties": {
      "ctx": {
        "type": "object"
      },
      "input": {},
      "loc": {
        "type": "array",
        "items": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "integer"
            }
          ]
        }
      },
      "msg": {
        "type": "string"
      },
      "type": {
        "type": "string"
      }
    }
  },
  "ValidationResult": {
    "type": "object",
    "required": [
      "valid",
      "total_hours",
      "capacity_hours",
      "errors"
    ],
    "properties": {
      "capacity_hours": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "number"
          },
          {
            "type": "null"
          }
        ]
      },
      "errors": {
        "type": "array",
        "items": {
          "type": "string"
        }
      },
      "total_hours": {
        "anyOf": [
          {
            "type": "integer"
          },
          {
            "type": "number"
          },
          {
            "type": "null"
          }
        ]
      },
      "valid": {
        "type": "boolean"
      }
    }
  },
  "WorkspaceLimits": {
    "type": "object",
    "required": [
      "max_input_chars",
      "max_queued_runs",
      "max_model_turns",
      "max_tool_calls",
      "max_revisions",
      "run_timeout_seconds",
      "max_clarification_questions",
      "max_clarification_answer_chars",
      "max_clarification_rounds",
      "capture_mode"
    ],
    "properties": {
      "capture_mode": {
        "type": "string",
        "enum": [
          "detailed",
          "metadata"
        ]
      },
      "max_clarification_answer_chars": {
        "type": "integer"
      },
      "max_clarification_questions": {
        "type": "integer"
      },
      "max_clarification_rounds": {
        "type": "integer"
      },
      "max_input_chars": {
        "type": "integer"
      },
      "max_model_turns": {
        "type": "integer"
      },
      "max_queued_runs": {
        "type": "integer"
      },
      "max_revisions": {
        "type": "integer"
      },
      "max_tool_calls": {
        "type": "integer"
      },
      "run_timeout_seconds": {
        "type": "integer"
      }
    }
  },
  "WorkspaceStatus": {
    "type": "object",
    "required": [
      "idle",
      "journal",
      "credential_configured",
      "provider_ready",
      "limits",
      "csrf_token"
    ],
    "properties": {
      "credential_configured": {
        "type": "boolean"
      },
      "csrf_token": {
        "type": "string"
      },
      "idle": {
        "type": "boolean"
      },
      "journal": {
        "type": "object",
        "additionalProperties": {
          "type": "integer"
        }
      },
      "limits": {
        "$ref": "#/components/schemas/WorkspaceLimits"
      },
      "provider_ready": {
        "type": "boolean"
      }
    }
  }
} as const;
export const operations = {
  "POST /api/v1/journal/purge": {
    "method": "POST",
    "path": "/api/v1/journal/purge",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Purge"
    },
    "response": {
      "$ref": "#/components/schemas/JournalPurge"
    }
  },
  "POST /api/v1/journal/{run_id}/delete": {
    "method": "POST",
    "path": "/api/v1/journal/{run_id}/delete",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Delete"
    },
    "response": {
      "$ref": "#/components/schemas/JournalDelete"
    }
  },
  "GET /api/v1/projects": {
    "method": "GET",
    "path": "/api/v1/projects",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {
        "limit": {
          "type": "integer",
          "minimum": 1,
          "maximum": 100
        },
        "after_id": {
          "anyOf": [
            {
              "type": "string",
              "pattern": "^[A-Za-z0-9_-]{1,64}$"
            },
            {
              "type": "null"
            }
          ]
        }
      },
      "additionalProperties": false
    },
    "response": {
      "type": "array",
      "items": {
        "$ref": "#/components/schemas/ProjectSummary"
      }
    }
  },
  "POST /api/v1/projects": {
    "method": "POST",
    "path": "/api/v1/projects",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/CreateProject"
    },
    "response": {
      "$ref": "#/components/schemas/ProjectOperation"
    }
  },
  "GET /api/v1/projects/{project_id}": {
    "method": "GET",
    "path": "/api/v1/projects/{project_id}",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "project_id"
      ],
      "properties": {
        "project_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/ProjectDetails"
    }
  },
  "GET /api/v1/projects/{project_id}/revisions/{revision}": {
    "method": "GET",
    "path": "/api/v1/projects/{project_id}/revisions/{revision}",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "project_id",
        "revision"
      ],
      "properties": {
        "project_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        },
        "revision": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9223372036854776000
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/ProjectDetails"
    }
  },
  "GET /api/v1/runs": {
    "method": "GET",
    "path": "/api/v1/runs",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {
        "limit": {
          "type": "integer",
          "minimum": 1,
          "maximum": 100
        },
        "before_id": {
          "anyOf": [
            {
              "type": "string",
              "pattern": "^[A-Za-z0-9_-]{1,64}$"
            },
            {
              "type": "null"
            }
          ]
        },
        "project_id": {
          "anyOf": [
            {
              "type": "string",
              "pattern": "^[A-Za-z0-9_-]{1,64}$"
            },
            {
              "type": "null"
            }
          ]
        }
      },
      "additionalProperties": false
    },
    "response": {
      "type": "array",
      "items": {
        "$ref": "#/components/schemas/RunSummary"
      }
    }
  },
  "POST /api/v1/runs": {
    "method": "POST",
    "path": "/api/v1/runs",
    "status": 202,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Start"
    },
    "response": {
      "$ref": "#/components/schemas/Accepted"
    }
  },
  "GET /api/v1/runs/{run_id}": {
    "method": "GET",
    "path": "/api/v1/runs/{run_id}",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/RunDetails"
    }
  },
  "POST /api/v1/runs/{run_id}/answer": {
    "method": "POST",
    "path": "/api/v1/runs/{run_id}/answer",
    "status": 202,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Answer"
    },
    "response": {
      "$ref": "#/components/schemas/Accepted"
    }
  },
  "POST /api/v1/runs/{run_id}/cancel": {
    "method": "POST",
    "path": "/api/v1/runs/{run_id}/cancel",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Consent"
    },
    "response": {
      "$ref": "#/components/schemas/RunDetails"
    }
  },
  "GET /api/v1/runs/{run_id}/events": {
    "method": "GET",
    "path": "/api/v1/runs/{run_id}/events",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {
        "after_seq": {
          "type": "integer",
          "minimum": 0,
          "maximum": 2000
        }
      },
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/EventPage"
    }
  },
  "GET /api/v1/runs/{run_id}/export": {
    "method": "GET",
    "path": "/api/v1/runs/{run_id}/export",
    "status": 200,
    "mode": "export",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {
        "format": {
          "type": "string",
          "enum": [
            "json",
            "jsonl",
            "summary"
          ]
        }
      },
      "additionalProperties": false
    }
  },
  "GET /api/v1/runs/{run_id}/recorded-result": {
    "method": "GET",
    "path": "/api/v1/runs/{run_id}/recorded-result",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/RecordedResult"
    }
  },
  "POST /api/v1/runs/{run_id}/retry": {
    "method": "POST",
    "path": "/api/v1/runs/{run_id}/retry",
    "status": 202,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Start"
    },
    "response": {
      "$ref": "#/components/schemas/Accepted"
    }
  },
  "POST /api/v1/runs/{run_id}/save": {
    "method": "POST",
    "path": "/api/v1/runs/{run_id}/save",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "body": {
      "$ref": "#/components/schemas/Consent"
    },
    "response": {
      "$ref": "#/components/schemas/ProjectOperation"
    }
  },
  "GET /api/v1/runs/{run_id}/stream": {
    "method": "GET",
    "path": "/api/v1/runs/{run_id}/stream",
    "status": 200,
    "mode": "stream",
    "pathParams": {
      "type": "object",
      "required": [
        "run_id"
      ],
      "properties": {
        "run_id": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_-]{1,64}$"
        }
      },
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {
        "after_seq": {
          "type": "integer",
          "minimum": 0,
          "maximum": 2000
        }
      },
      "additionalProperties": false
    }
  },
  "GET /api/v1/workspace": {
    "method": "GET",
    "path": "/api/v1/workspace",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/WorkspaceStatus"
    }
  },
  "GET /health": {
    "method": "GET",
    "path": "/health",
    "status": 200,
    "mode": "json",
    "pathParams": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "query": {
      "type": "object",
      "required": [],
      "properties": {},
      "additionalProperties": false
    },
    "response": {
      "$ref": "#/components/schemas/Health"
    }
  }
} as const;
