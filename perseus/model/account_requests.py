from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from perseus.datamanager import AccountRequestStatus


class AccountRequestDecision(str, Enum):
    APPROVE = "approve"
    DENY = "deny"


class AccountRequestDecisionPayload(BaseModel):
    decision: AccountRequestDecision


class AccountRequestResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(default=None, alias="_id")
    person_oid: str
    tos_confirmation: bool
    privacy_policy_confirmation: bool
    status: AccountRequestStatus


class AccountRequestListResponse(BaseModel):
    requests: list[AccountRequestResponse] = Field(default_factory=list)
