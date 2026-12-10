"""Strict HTTP inputs. All authority remains with the shared manager."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from planforge.run_manager import RunOptions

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
    answers: Annotated[list[Annotated[str, StringConstraints(min_length=1, max_length=32000)]],
                       Field(min_length=1, max_length=32)]
    submission_id: SubmissionId


class CreateProject(Input):
    project_id: Identifier
    name: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    capture_mode: CaptureMode | None = None


class Consent(Input):
    approved: bool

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
