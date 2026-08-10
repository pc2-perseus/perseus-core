from datetime import datetime

from pydantic import BaseModel, Field, field_validator, validate_email


class UserInvitationResponse(BaseModel):
    oid: str = Field(..., alias="_id", description="Invitation object id.")
    email: str = Field(..., description="Invited email address.")
    compute_project: str = Field(..., description="Compute project id.")
    created: datetime = Field(..., description="Invitation creation timestamp.")


class UserInvitationListResponse(BaseModel):
    items: list[UserInvitationResponse] = Field(default_factory=list)


class InviteUserPayload(BaseModel):
    compute_project_id: str = Field(..., description="Compute project id.")
    email: str = Field(
        ...,
        description="Email of person to be invited to project.",
    )

    @field_validator("email")
    @classmethod
    def email_is_valid(cls, value: str) -> str:
        validate_email(value)
        return value
