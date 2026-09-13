from dataclasses import dataclass
from typing import Any, ClassVar, Literal

from perseus.datamanager.ProjectWorkflow.Trigger import (
    TriggerFiring,
    TriggerPollContext,
    WorkflowTrigger,
    WorkflowTriggerPayload,
    WorkflowTriggerResponse,
)


@dataclass(kw_only=True)
class WorkflowTriggerEvent(WorkflowTrigger):
    """A workflow trigger that fires when a named event was observed."""

    TYPE: ClassVar[str] = "event"

    event: str

    def poll(self, context: TriggerPollContext) -> list[TriggerFiring]:
        """
        Returns every firing recorded for this trigger's event name.

        The engine drains all events observed since the last tick and hands
        them to `context.events` before polling any trigger, so this is a
        pure lookup - the trigger itself holds no runtime state.

        :param context: The window, carrying the drained events
        :type context: TriggerPollContext
        :return: The firings recorded for this trigger's event, if any
        :rtype: list[TriggerFiring]
        """
        return context.events.get(self.event, [])

    def get_response(self) -> WorkflowTriggerResponse:
        return WorkflowTriggerEventResponse(id=self._id.__str__(), event=self.event)

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> list[str]:
        if not payload["event"].strip():
            return ["Workflow trigger field 'event' must not be blank"]
        return []


class WorkflowTriggerEventPayload(WorkflowTriggerPayload):
    type: Literal["event"] = "event"
    event: str


class WorkflowTriggerEventResponse(
    WorkflowTriggerEventPayload, WorkflowTriggerResponse
):
    pass
