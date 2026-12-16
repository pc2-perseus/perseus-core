from pydantic import BaseModel, ConfigDict, Field, StrictBool

from perseus.datamanager import AccountRequestStatus


class AccountRequestSubmission(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tos_confirmation: StrictBool = False
    privacy_policy_confirmation: StrictBool = False


class OwnAccountRequestResponse(BaseModel):
    status: AccountRequestStatus | None = Field(
        default=None,
        description="Null when no request exists; otherwise OPEN, APPROVED, or DENIED.",
    )
