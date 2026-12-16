from typing import Any

from pydantic import BaseModel, Field


class ProjectSearchQueryParams(BaseModel):
    page: int = Field(
        default=1,
        ge=0,
        description="Page number (1 is the first page; 0 also selects the first page).",
    )
    size: int = Field(default=50, ge=1, le=50, description="Page size, defaults to 50.")
    search: str | None = None
    project_type: list[str] | None = None
    call: list[str] | None = None
    is_active: list[bool] | None = None
    source: list[str] | None = None
    followup: list[bool] | None = None
    requested_resources: list[str] | None = None
    granted_resources: list[str] | None = None
    organization: list[str] | None = None
    scientific_field: list[str] | None = None
    state: list[str] | None = None
    person_oid: list[str] | None = None


class ProjectSearchRequest(BaseModel):
    # Retain the existing HTTP 400 response for missing search/filters (#285).
    search: str | None = Field(
        default=None,
        description="Required. Use an empty string for no text restriction.",
    )
    filters: dict[str, list[str | int | float | bool]] | None = Field(
        default=None, description="Required. Use an empty object for no filters."
    )
    page: int | None = Field(
        default=None,
        description="One-based page number. Only used when size is also supplied.",
    )
    size: int | None = Field(
        default=None,
        description="Optional result limit. Omit, use null or 0 for all matches.",
    )


class ProjectSearchDatabaseItemResponse(BaseModel):
    """Metadata for the existing ProjectSearch JSON representation."""

    oid: str | None = Field(alias="_id")
    files: dict[str, str]
    file_tags: dict[str, list[str]]


class ProjectSearchSourceResponse(ProjectSearchDatabaseItemResponse):
    name: str
    foreign_id: int | str
    created: str  # Preserve datetime.isoformat() offsets and precision.
    is_followup: bool
    predecessor_id: str | None
    raw: dict[str, Any]


class ProjectSearchScientificFieldResponse(ProjectSearchDatabaseItemResponse):
    version: str
    subject_id: str
    name: str | None
    research_area: str | None
    scientific_discipline: str | None


class ProjectSearchResourceOverwriteResponse(ProjectSearchDatabaseItemResponse):
    overwrite_id: str
    type: str
    start: str
    end: str
    value: str | float | int | None
    comment: str | None


class ProjectSearchResourceResponse(ProjectSearchDatabaseItemResponse):
    resource_id: str
    value: float | int
    start: str
    end: str
    compute_project_id: str | None
    partitions: list[str]
    overwrites: list[ProjectSearchResourceOverwriteResponse]
    priority: int
    blocked: bool


class ProjectSearchLimitOverwriteResponse(ProjectSearchDatabaseItemResponse):
    overwrite_id: str
    type: str
    start: str
    end: str
    value: str | float | int | None
    comment: str | None


class ProjectSearchLimitResponse(ProjectSearchDatabaseItemResponse):
    limit_id: str
    value: float | int
    start: str
    end: str
    affected_users: list[str] | None
    compute_project_id: str | None
    overwrites: list[ProjectSearchLimitOverwriteResponse]


class ProjectSearchComputeProjectResponse(ProjectSearchDatabaseItemResponse):
    compute_project_id: str
    member_ids: list[str]
    custom_fields: dict[str, Any]


class ProjectSearchPublicationDetailsResponse(ProjectSearchDatabaseItemResponse):
    source: str
    title: str | None
    authors: list[str]
    abstract: str | None
    venue: str | None
    publisher: str | None
    year: int | None
    citation_count: int | None
    journal: str | None
    bibtex: str | None
    created: str | None


class ProjectSearchPublicationResponse(ProjectSearchDatabaseItemResponse):
    type: str
    content: str
    details: list[ProjectSearchPublicationDetailsResponse]


class ProjectSearchDataDeletionPeriodResponse(ProjectSearchDatabaseItemResponse):
    state_id: str
    key: str
    additional_period: float | None


class ProjectSearchFundingResponse(ProjectSearchDatabaseItemResponse):
    agency: str
    identifier: str | None


class ProjectSearchPublicInformationResponse(ProjectSearchDatabaseItemResponse):
    approval: bool
    rejection_reason: str | None
    title: str | None
    description: str | None
    links: list[str]


class ProjectSearchStateEventResponse(BaseModel):
    state_id: str
    value: list[str] | None
    comment: str | None
    by: str | None
    occurred: str
    state_overwrite: list[str] | None


class ProjectSearchStateMachineResponse(BaseModel):
    current_states: list[str]
    events: list[ProjectSearchStateEventResponse]
    graph: str


class ProjectSearchItemResponse(ProjectSearchDatabaseItemResponse):
    abbreviation: str | None
    title: str | None
    description: str | None
    project_type: str | None
    call: str | None
    source: ProjectSearchSourceResponse | None
    affiliation_id: str | None
    principal_investigator_id: str | None
    person_of_contact_id: str | None
    member_ids: list[str]
    scientific_fields: list[ProjectSearchScientificFieldResponse]
    start: str | None
    end: str | None
    requested_resources: list[ProjectSearchResourceResponse]
    granted_resources: list[ProjectSearchResourceResponse]
    requested_limits: list[ProjectSearchLimitResponse]
    granted_limits: list[ProjectSearchLimitResponse]
    compute_projects: list[ProjectSearchComputeProjectResponse]
    publications: list[ProjectSearchPublicationResponse]
    data_deletion_periods: list[ProjectSearchDataDeletionPeriodResponse]
    funding: list[ProjectSearchFundingResponse]
    public_information: ProjectSearchPublicInformationResponse
    state_machine: ProjectSearchStateMachineResponse
    custom_fields: dict[str, Any]
    is_active: bool


class ProjectSearchFilterOptionResponse(BaseModel):
    label: str
    value: str | int | float | bool


class ProjectSearchFilterResponse(ProjectSearchDatabaseItemResponse):
    filter_id: str
    name: str
    options: list[ProjectSearchFilterOptionResponse]


class ProjectSearchResponse(BaseModel):
    projects: list[ProjectSearchItemResponse]
    count: int


class ProjectSearchFiltersResponse(BaseModel):
    filters: list[ProjectSearchFilterResponse]


class ProjectSearchProjectResponse(BaseModel):
    project: ProjectSearchItemResponse | None


class ProjectSearchCheckResponse(BaseModel):
    pass
