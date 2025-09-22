import json
from dataclasses import dataclass
from typing import Any

from perseus.state_machine import (StateMachine, StateMachineJSONDecoder,
                                   StateMachineJSONEncoder)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class TempStateStorage(DatabaseItem):
    """
    This class is used to store temporary data for a project for its lifetime inside a state component.

    :param state_id: The id of the state
    :type state_id: str
    :param project_id: The id of the project
    :type project_id: str
    :param content: The content of the storage
    :type content: dict[str, Any]
    :param state_machine: The internal state machine for the project inside the state
    :type state_machine: StateMachine
    """

    state_id: str
    project_id: str
    content: dict[str, Any]
    state_machine: StateMachine

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        data["state_machine"] = json.dumps(
            self.state_machine, cls=StateMachineJSONEncoder
        )

        return data

    @classmethod
    def load(cls, **kwargs) -> "TempStateStorage":
        kwargs["state_machine"] = json.loads(
            kwargs["state_machine"], cls=StateMachineJSONDecoder
        )

        return TempStateStorage(**kwargs)
