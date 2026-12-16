from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProjectSourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    foreign_id: int | str
    is_followup: bool
    predecessor_id: str | None


class ProjectComputeProjectResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compute_project_id: str


class ProjectStateMachineResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_states: list[str]


class ProjectDetailResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., alias="_id")
    abbreviation: str | None
    title: str | None
    description: str | None
    project_type: str | None
    source: ProjectSourceResponse | None
    affiliation_id: str | None
    principal_investigator_id: str | None
    person_of_contact_id: str | None
    scientific_fields: list[dict[str, Any]]
    start: datetime | None
    end: datetime | None
    is_active: bool
    granted_resources: list[dict[str, Any]]
    granted_limits: list[dict[str, Any]]
    compute_projects: list[ProjectComputeProjectResponse]
    publications: list[dict[str, Any]]
    state_machine: ProjectStateMachineResponse
