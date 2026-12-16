from pydantic import BaseModel, ConfigDict, Field


class ResponsibleUserResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., alias="_id")
    username: str | None
    title: str | None
    firstname: str
    lastname: str
    email: str


class ResponsibleUsersResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    principal_investigator: ResponsibleUserResponse | None
    person_of_contact: ResponsibleUserResponse | None
