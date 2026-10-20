from datetime import datetime
from pydantic import BaseModel, Field


class AssignedTaskResponse(BaseModel):
    id: str = Field(..., description="Task identifier.")
    state_id: str = Field(..., description="State that owns the task.")
    title: str = Field(..., description="Human-readable task title.")
    project_id: str = Field(..., description="Related project object id.")
    project_type: str | None = Field(
        default=None,
        description="Project type displayed in the frontend.",
    )
    assignee: str | None = Field(
        default=None,
        description="Username of the assigned user.",
    )
    created: datetime | None = Field(
        default=None,
        description="Task creation timestamp.",
    )
    due: datetime | None = Field(
        default=None,
        description="Task due timestamp.",
    )


class AssignedTaskListResponse(BaseModel):
    tasks: list[AssignedTaskResponse] = Field(
        default_factory=list,
        description="Tasks assigned to the current user.",
    )
