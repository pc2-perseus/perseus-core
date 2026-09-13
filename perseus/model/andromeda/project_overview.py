from datetime import datetime

from pydantic import BaseModel, Field


class SearchModel(BaseModel):
    search: str | None = Field(
        default=None, description="Public title/description search."
    )
    project_types: list[str] | None = Field(
        default=None,
        description="Project types to include.",
    )
    scientific_fields: list[str] | None = Field(
        default=None,
        description="Scientific fields as '<version>/<subject_id>'.",
    )
    page: int = Field(default=1, description="Page number, starting at 1.")
    page_size: int = Field(default=30, description="Page size, max 30.")


class PublicProjectInformationResponse(BaseModel):
    title: str | None = Field(default=None, description="Public project title.")
    description: str | None = Field(
        default=None, description="Public project description."
    )
    links: list[str] = Field(default_factory=list, description="Public links.")


class PublicProjectScientificFieldResponse(BaseModel):
    version: str = Field(..., description="DFG classification version.")
    subject_id: str = Field(..., description="DFG subject id.")
    name: str | None = Field(default=None, description="Scientific field name.")
    research_area: str | None = Field(default=None, description="Research area name.")
    scientific_discipline: str | None = Field(
        default=None, description="Scientific discipline name."
    )


class PublicProjectOverviewResponse(BaseModel):
    project_oid: str = Field(..., description="Project object id.")
    start: datetime = Field(..., description="Project start date.")
    end: datetime = Field(..., description="Project end date.")
    project_type: str | None = Field(default=None, description="Project type.")
    scientific_fields: list[PublicProjectScientificFieldResponse] = Field(
        default_factory=list,
        description="Scientific fields with human-readable classification names.",
    )
    public_information: PublicProjectInformationResponse = Field(
        ..., description="Public project information."
    )
    principal_investigator: str | None = Field(
        default=None,
        description="Full name of the principal investigator.",
    )
    affiliation: str | None = Field(
        default=None,
        description="Principal organization of the project affiliation.",
    )
    public_image_url: str | None = Field(
        default=None,
        description="URL for the public project image, if one exists.",
    )


class PublicProjectOverviewListResponse(BaseModel):
    items: list[PublicProjectOverviewResponse] = Field(default_factory=list)
    count: int = Field(..., description="Total matching public projects.")


class PublicProjectOverviewFiltersResponse(BaseModel):
    project_types: list[str] = Field(default_factory=list)
    scientific_fields: list[PublicProjectScientificFieldResponse] = Field(
        default_factory=list
    )
