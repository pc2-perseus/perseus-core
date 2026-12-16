from dataclasses import dataclass
from enum import Enum
from typing import Any

from .DatabaseItem import DatabaseItem
from .db_field import db_field


class AccountRequestStatus(Enum):
    OPEN = "OPEN"
    APPROVED = "APPROVED"
    DENIED = "DENIED"


@dataclass(kw_only=True)
class AccountRequest(DatabaseItem):
    """An account request associated with a Person.

    :param person_oid: The OID of the associated Person
    :type person_oid: str
    :param tos_confirmation: Whether the user confirmed the Terms of Service
    :type tos_confirmation: bool
    :param privacy_policy_confirmation: Whether the user confirmed the privacy policy
    :type privacy_policy_confirmation: bool
    :param status: The current request status
    :type status: AccountRequestStatus
    """

    person_oid: str = db_field(unique=True)
    tos_confirmation: bool
    privacy_policy_confirmation: bool = False
    status: AccountRequestStatus = AccountRequestStatus.OPEN

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["status"] = self.status.value
        return data

    @classmethod
    def load(cls, **kwargs) -> "AccountRequest":
        if "status" in kwargs:
            kwargs["status"] = AccountRequestStatus(kwargs["status"])
        return AccountRequest(**kwargs)
