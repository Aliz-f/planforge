"""Strict HTTP inputs. All authority remains with the shared manager."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from planforge.run_manager import RunOptions
from planforge.journal import RunRecord, JournalEvent, Artifact
from planforge.memory import ProjectSummary
from planforge.clarification import MAX_QUESTIONS, MAX_ANSWER_CHARS, valid_answer
from planforge.schemas import (PlanResult, Requirement, Architecture, Task,
                               DeferredRequirement, RetrievedChunk)

Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
SubmissionId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
CaptureMode = Literal["detailed", "metadata"]


class Input(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Start(Input):
    request: Annotated[str, StringConstraints(min_length=1, max_length=32000)]
    capacity_hours: Annotated[float, Field(gt=0)]
    critic_enabled: bool = False
    interactive: bool = False
    capture_mode: CaptureMode | None = None
    project_id: Identifier | None = None
    submission_id: SubmissionId

    @field_validator("capacity_hours", mode="before")
    @classmethod
    def numeric(cls, value):
        if type(value) not in (int, float):
            raise ValueError("Expected a JSON number")
        return value

    def options(self):
        return RunOptions(self.capacity_hours, self.critic_enabled, self.interactive,
                          self.capture_mode, self.project_id)


class Answer(Input):
    answers: Annotated[list[Annotated[str, StringConstraints(min_length=1, max_length=MAX_ANSWER_CHARS)]],
                       Field(min_length=1, max_length=MAX_QUESTIONS)]
    submission_id: SubmissionId

    @field_validator("answers")
    @classmethod
    def printable(cls, values):
        if not all(valid_answer(value) for value in values):
            raise ValueError("Provide nonempty printable answers")
        return values


class CreateProject(Input):
    project_id: Identifier
    name: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    capture_mode: CaptureMode | None = None

    @field_validator("name")
    @classmethod
    def printable(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError("Provide a nonempty printable project name")
        return value


class Consent(Input):
    approved: Annotated[bool, Field(json_schema_extra={"const": True})]

    @field_validator("approved")
    @classmethod
    def explicit(cls, value):
        if value is not True:
            raise ValueError("Explicit approval required")
        return value


class Purge(Input):
    confirmation: Literal["PURGE"]


class Delete(Input):
    confirmation: Identifier


class Accepted(BaseModel):
    run_id: Identifier
    accepted: Literal[True] = True

class RunSummary(BaseModel):
    run_id: str
    state: str
    project_id: str | None
    parent_run_id: str | None
    created_at: str
    capture_mode: str
    operation: str | None
    outcome: str | None
    elapsed_ms: int | None


class Control(BaseModel):
    session_state: str
    updated_at: str


class RunDetails(BaseModel):
    run: RunRecord
    control: Control | None
    result: PlanResult | None
    elapsed_ms: int | None
    live_pending: bool
    workspace_idle: bool
    save_available: bool
    successor_run_id: str | None
    operation_settlement_unknown: bool


class PageStatus(BaseModel):
    state: str
    control: Control | None
    live_pending: bool
    workspace_idle: bool
    operation_settlement_unknown: bool
    successor_run_id: str | None


class EventPage(BaseModel):
    run: RunRecord
    control: Control | None
    events: list[JournalEvent]
    artifacts: list[Artifact]
    cursor: int
    more: bool
    status: PageStatus


class WorkspaceLimits(BaseModel):
    max_input_chars: int
    max_queued_runs: int
    max_model_turns: int
    max_tool_calls: int
    max_revisions: int
    run_timeout_seconds: int
    max_clarification_questions: int
    max_clarification_answer_chars: int
    max_clarification_rounds: int
    capture_mode: CaptureMode


class WorkspaceStatus(BaseModel):
    idle: bool
    journal: dict[str, int]
    credential_configured: bool
    provider_ready: bool
    limits: WorkspaceLimits
    csrf_token: str


class ProjectDetails(BaseModel):
    id: str
    name: str
    revision: int
    updated_at: str
    run_id: str | None
    requirements: list[Requirement]
    assumptions: list[str]
    architecture: Architecture | None
    tasks: list[Task]
    deferred_requirements: list[DeferredRequirement]
    decisions: list[str]
    capacity_hours: float | int | None
    knowledge_sources: list[RetrievedChunk]


class RecordedResult(BaseModel):
    provenance: Literal["recorded"]
    run: RunRecord
    artifact: Artifact

class Health(BaseModel):
    ready: bool


class ProjectOperation(BaseModel):
    stage: str
    operation: Literal["create_project", "save_project_plan"]
    status: Literal["committed", "rejected", "unknown", "cancelled", "error", "not_authorized"]
    revision: int | None
    error_code: str | None
    reconciled: bool
    write_attempted: bool
    project_id: str
    journal_run_id: str
    journal_status: str


class JournalDelete(BaseModel):
    operation: Literal["delete"]
    deleted: bool
    run_id: str


class JournalPurge(BaseModel):
    operation: Literal["purge"]
    removed: int
