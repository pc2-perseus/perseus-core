from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from perseus.datamanager import DatabaseItem


@dataclass(kw_only=True)
class WorkflowEvent(DatabaseItem):
    """
    A durable record of an event a `WorkflowTriggerEvent` may fire on.

    Blinker signals are instantaneous and in-process only, but the engine
    only looks for new work once per tick. `WorkflowEventListener` turns a
    signal into one of these rows as soon as it fires, so the next tick can
    pick it up even across a restart. Once a tick has handed a row to the
    matching triggers, it is marked `consumed` rather than deleted, so it
    still counts as evidence if anything needs to be replayed for debugging.

    :ivar event: The signal name this occurrence was recorded for.
    :type event: str
    :ivar occurred: When the event was observed.
    :type occurred: datetime
    :ivar payload: The event's payload, sanitized to JSON-safe values.
    :type payload: dict[str, Any]
    :ivar project_oid: The project this occurrence applies to, if the
        payload identified one. None means it applies to every subscriber.
    :type project_oid: str | None
    :ivar consumed: Whether an engine tick has already handed this occurrence
        to its triggers.
    :type consumed: bool
    """

    event: str = field(metadata={"db": {"index": True}})
    occurred: datetime
    payload: dict[str, Any] = field(default_factory=dict)
    project_oid: str | None = None
    consumed: bool = field(default=False, metadata={"db": {"index": True}})

    def db_repr(self) -> dict:
        data: dict[str, Any] = self.__dict__.copy()
        data["occurred"] = self.occurred.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["occurred"] = datetime.fromisoformat(kwargs["occurred"])
        return cls(**kwargs)
