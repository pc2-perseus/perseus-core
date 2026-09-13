from typing import Annotated

from pydantic import Field

from .WorkflowAction import (
    WorkflowAction,
    WorkflowActionPayload,
    WorkflowActionResponse,
)
from .WorkflowActionEventTrigger import (
    WorkflowActionEventTrigger,
    WorkflowActionEventTriggerPayload,
    WorkflowActionEventTriggerResponse,
)
from .WorkflowActionSendEmail import (
    WorkflowActionSendEmail,
    WorkflowActionSendEmailPayload,
    WorkflowActionSendEmailResponse,
)

type WorkflowActionPayloadUnion = Annotated[
    WorkflowActionSendEmailPayload | WorkflowActionEventTriggerPayload,
    Field(discriminator="type"),
]
type WorkflowActionResponseUnion = Annotated[
    WorkflowActionSendEmailResponse | WorkflowActionEventTriggerResponse,
    Field(discriminator="type"),
]

# Single source of truth for resolving an action's `type` discriminator to its
# concrete class. Shared by validation, payload-to-domain construction and
# Workflow.load()/db_repr(). Adding a new action type only requires adding
# its class here (and to the payload/response unions above).
WORKFLOW_ACTION_TYPES: dict[str, type[WorkflowAction]] = {
    action_type.TYPE: action_type
    for action_type in (WorkflowActionSendEmail, WorkflowActionEventTrigger)
}
