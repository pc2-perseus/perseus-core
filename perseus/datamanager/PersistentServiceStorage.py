from dataclasses import dataclass
from typing import Any

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class PersistentServiceStorage(DatabaseItem):
    """
    This class is used to store persistent data for a service component.

    :param service_id: The id of the service component.
    :type service_id: str
    :param content: The content of the storage
    :type content: dict[str, Any]
    """

    service_id: str
    content: dict[str, Any]
