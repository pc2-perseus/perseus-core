from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar

from pydantic import BaseModel

from perseus.datamanager import DatabaseItem


@dataclass(frozen=True, kw_only=True)
class TriggerFiring:
    """
    One occurrence of a trigger firing, produced by `WorkflowTrigger.poll()`.

    :ivar occurred: The timezone-aware, UTC moment the trigger fired.
    :type occurred: datetime
    :ivar payload: Data carried by the firing (for example an event's payload).
    :type payload: dict[str, Any]
    :ivar project_oid: If set, the firing applies only to this project's
        subscription. If None, it applies to every subscriber.
    :type project_oid: str | None
    """

    occurred: datetime
    payload: dict[str, Any] = field(default_factory=dict)
    project_oid: str | None = None


@dataclass(kw_only=True)
class TriggerPollContext:
    """
    The window a single engine tick asks every trigger to look at.

    :ivar since: The exclusive lower bound of the window (the previous tick).
    :type since: datetime
    :ivar now: The inclusive upper bound of the window (the current tick).
    :type now: datetime
    :ivar events: Firings observed by event triggers since the last tick,
        keyed by event name.
    :type events: dict[str, list[TriggerFiring]]
    """

    since: datetime
    now: datetime
    events: dict[str, list[TriggerFiring]] = field(default_factory=dict)


@dataclass(kw_only=True)
class WorkflowTrigger(DatabaseItem, ABC):
    """
    Abstract base class for all workflow triggers.

    A trigger decides when a workflow is executed. Concrete implementations
    (e.g. time-based triggers) are database items and are stored in their
    own collection named after the concrete class.
    """

    # The trigger name persisted with the trigger so that
    # Workflow.load() can resolve the concrete class without inspecting
    # which fields happen to be present. Every concrete subclass must set
    # this to the same value as its payload/response `type` literal.
    TYPE: ClassVar[str]

    @abstractmethod
    def poll(self, context: TriggerPollContext) -> list[TriggerFiring]:
        """
        Returns every firing of this trigger within the given window.

        Called once per engine tick. A trigger must be able to look back over
        an arbitrary window (not just "now") so that occurrences missed while
        PERSEUS was not running can still be caught up on the next tick.

        :param context: The window (and any drained events) to look at
        :type context: TriggerPollContext
        :return: Zero or more firings; an empty list if the trigger did not
            fire within the window
        :rtype: list[TriggerFiring]
        """

    @abstractmethod
    def get_response(self) -> WorkflowTriggerResponse:
        """
        Provides an abstract method for generating a response using the `BaseModel` type.

        This method is intended to be implemented by subclasses and must return an instance
        of `BaseModel` containing the desired response data.

        :raises NotImplementedError: If the method is not implemented by a subclass.

        :return: An instance of `BaseModel` containing the generated or processed response.
        :rtype: BaseModel
        """

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> list[str]:
        """Return semantic validation errors for a trigger payload."""
        return []


class WorkflowTriggerPayload(BaseModel, ABC):
    pass


class WorkflowTriggerResponse(WorkflowTriggerPayload):
    id: str
