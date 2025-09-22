from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from perseus.datamanager.DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class ActiveSession(DatabaseItem):
    """
    This class represents an active session for PERSEUS.

    :param username: The username of the session
    :type username: str
    :param expires: When the session will expire
    :type expires: datetime
    :param is_api_token: If the session is provided by an API token
    :type is_api_token: bool
    :param blocked: If the session is blocked
    :type blocked: bool
    :param api_permissions: The permissions of the session if it is an API token
    :type api_permissions: list[tuple[str, str]]
    """

    username: str
    expires: datetime
    is_api_token: bool = False
    blocked: bool = False
    one_time_use: bool = False
    api_permissions: list[tuple[str, str]] = field(default_factory=list)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["expires"] = self.expires.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "ActiveSession":

        kwargs["expires"] = datetime.fromisoformat(kwargs["expires"])

        return ActiveSession(**kwargs)
