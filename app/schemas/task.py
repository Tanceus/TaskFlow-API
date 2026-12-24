from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.enums import TaskPriority, TaskStatus
from app.schemas.validators import reject_nul


def _strip_text(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = TaskStatus.pending
    priority: TaskPriority = TaskPriority.medium
    due_date: datetime | None = None

    _no_nul = field_validator("title", "description")(reject_nul)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        return _strip_text(value)

    @field_validator("description", mode="before")
    @classmethod
    def blank_description_is_null(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: datetime | None = None

    _no_nul = field_validator("title", "description")(reject_nul)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        return _strip_text(value)

    @field_validator("description", mode="before")
    @classmethod
    def blank_description_is_null(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("title", "status", "priority")
    @classmethod
    def reject_null(cls, value: object) -> object:
        # Leaving a field out keeps its value. Defaults skip this check, so only an explicit null fails.
        if value is None:
            raise ValueError("cannot be null")
        return value

    @model_validator(mode="after")
    def require_a_change(self) -> "TaskUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        return self


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: datetime | None
    owner_id: int
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class TaskListResponse(BaseModel):
    items: list[TaskRead]
    total: int
    page: int
    page_size: int
    pages: int
