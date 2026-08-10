from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    person_id: str = Field(..., description="Person object id.")
    username: str | None = Field(default=None, description="Username of the person.")
    title: str | None = Field(default=None, description="Optional title.")
    firstname: str = Field(..., description="First name.")
    lastname: str = Field(..., description="Last name.")
    email: str = Field(..., description="Email address.")
    compute_project_ids: list[str] = Field(
        default_factory=list,
        description="Compute projects this person is a member of.",
    )


class UserListResponse(BaseModel):
    items: list[UserResponse] = Field(default_factory=list)


class AddUserPayload(BaseModel):
    compute_project_id: str = Field(..., description="Compute project id.")
    person_id: str = Field(
        ...,
        description="Person object id.",
    )


class UserDeletePayload(BaseModel):
    compute_project_id: str = Field(..., description="Compute project id.")
    person_id: str = Field(..., description="Person object id.")


class MakePcPayload(BaseModel):
    person_id: str = Field(..., description="Person object id.")


class AcceptInvitationPayload(BaseModel):
    invitation_id: str = Field(..., description="Invitation object id.")
    token: str = Field(..., description="Invitation token.")
