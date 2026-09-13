from typing import Annotated

from pydantic import Field

from .WorkflowTrigger import (
    TriggerFiring,
    TriggerPollContext,
    WorkflowTrigger,
    WorkflowTriggerPayload,
    WorkflowTriggerResponse,
)
from .WorkflowTriggerEvent import (
    WorkflowTriggerEvent,
    WorkflowTriggerEventPayload,
    WorkflowTriggerEventResponse,
)
from .WorkflowTriggerTime import (
    WorkflowTriggerTime,
    WorkflowTriggerTimePayload,
    WorkflowTriggerTimeResponse,
)

type WorkflowTriggerPayloadUnion = Annotated[
    WorkflowTriggerTimePayload | WorkflowTriggerEventPayload,
    Field(discriminator="type"),
]
type WorkflowTriggerResponseUnion = Annotated[
    WorkflowTriggerTimeResponse | WorkflowTriggerEventResponse,
    Field(discriminator="type"),
]

# Single source of truth for resolving a trigger's `type` discriminator to its
# concrete class. Shared by validation, payload-to-domain construction and
# Workflow.load()/db_repr(). Adding a new trigger type only requires adding
# its class here (and to the payload/response unions above).
WORKFLOW_TRIGGER_TYPES: dict[str, type[WorkflowTrigger]] = {
    trigger_type.TYPE: trigger_type
    for trigger_type in (WorkflowTriggerTime, WorkflowTriggerEvent)
}
