from dataclasses import dataclass
from typing import Any

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class PersistentStateStorage(DatabaseItem):
    """
    This class is used to store persistent data for a state component.

    :param state_id: The id of the state
    :type state_id: str
    :param content: The content of the storage
    :type content: dict[str, Any]
    """

    state_id: str
    content: dict[str, Any]
