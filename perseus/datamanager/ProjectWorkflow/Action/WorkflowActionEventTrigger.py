from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Literal

from perseus.datamanager import Project
from perseus.datamanager.ProjectWorkflow.Action import (
    WorkflowAction,
    WorkflowActionPayload,
    WorkflowActionResponse,
)
from perseus.utils.signals import create_and_send_signal

if TYPE_CHECKING:
    from perseus.datamanager.ProjectWorkflow import Workflow


@dataclass(kw_only=True)
class WorkflowActionEventTrigger(WorkflowAction):
    """
    Represents a workflow action that triggers an event signal.

    This class encapsulates the behavior for creating and sending an event signal
    triggered by a workflow action. It includes functionality for defining the event
    name, optional payload, and executing the signal sending process during a workflow.

    :ivar event_name: Name of the event to be triggered.
    :type event_name: str
    :ivar payload: Optional dictionary containing additional data to include in the
                  event signal. This payload is fixed and does not change based on other inputs.
    :type payload: dict[str, Any] | None
    """

    TYPE: ClassVar[str] = "event_trigger"

    event_name: str
    payload: dict[str, Any] | None = None

    def run(self, project: Project, workflow: "Workflow"):
        # send event signal
        payload = {
            "project_id": project._id,
            "workflow_id": workflow._id,
            **(self.payload or {}),
        }

        create_and_send_signal(self, self.event_name, payload=payload)

    def get_response(self) -> WorkflowActionEventTriggerResponse:
        return WorkflowActionEventTriggerResponse(
            id=self._id.__str__(), event_name=self.event_name, payload=self.payload
        )

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> list[str]:
        if not payload["event_name"].strip():
            return ["Workflow action field 'event_name' must not be blank"]
        return []


class WorkflowActionEventTriggerPayload(WorkflowActionPayload):
    type: Literal["event_trigger"] = "event_trigger"
    event_name: str
    payload: dict[str, Any] | None = None


class WorkflowActionEventTriggerResponse(
    WorkflowActionEventTriggerPayload, WorkflowActionResponse
):
    pass
