from abc import ABC, abstractmethod
from dataclasses import dataclass
from collections.abc import Sequence
from typing import Any

from perseus.datamanager.ProjectWorkflow import (
    Workflow,
    WorkflowConditionPayload,
    WorkflowPayload,
)
from perseus.datamanager.ProjectWorkflow.Action import (
    WORKFLOW_ACTION_TYPES,
    WorkflowAction,
    WorkflowActionPayloadUnion,
)
from perseus.datamanager.ProjectWorkflow.Trigger import (
    WORKFLOW_TRIGGER_TYPES,
    WorkflowTrigger,
    WorkflowTriggerEventPayload,
    WorkflowTriggerPayloadUnion,
    WorkflowTriggerTime,
    WorkflowTriggerTimePayload,
)
from perseus.datamanager.ProjectWorkflow.WorkflowCondition import WorkflowCondition


@dataclass
class WorkflowValidationResponse:
    is_valid: bool = True
    errors: list[str] | None = None


class WorkflowProvider(ABC):
    # Single source of truth for resolving a payload's `type` discriminator
    # to its domain class, shared by validation (here), construction
    # (DatabaseWorkflowProvider._to_trigger/_to_action) and persistence
    # (Workflow.load()/db_repr()). Defined once in the datamanager package;
    # aliased here so existing callers of WorkflowProvider._TRIGGER_TYPES /
    # _ACTION_TYPES keep working unchanged.
    _TRIGGER_TYPES: dict[str, type[WorkflowTrigger]] = WORKFLOW_TRIGGER_TYPES
    _ACTION_TYPES: dict[str, type[WorkflowAction]] = WORKFLOW_ACTION_TYPES

    @abstractmethod
    def get_all_workflows(self) -> list[Workflow]:
        pass

    @abstractmethod
    def get_workflow(self, workflow_id: str) -> Workflow | None:
        pass

    @abstractmethod
    def create_workflow(self, workflow: WorkflowPayload) -> Workflow:
        pass

    @abstractmethod
    def update_workflow(self, workflow_id: str, workflow: WorkflowPayload) -> Workflow:
        pass

    @abstractmethod
    def delete_workflow(self, workflow_id: str) -> bool:
        pass

    def validate_workflow(
        self, workflow: WorkflowPayload
    ) -> WorkflowValidationResponse:
        errors: list[str] = []

        for trigger in workflow.triggers:
            trigger_validation = self.validate_workflow_trigger(trigger)
            errors.extend(trigger_validation.errors or [])

        errors.extend(self._validate_trigger_contradictions(workflow.triggers))

        for condition in workflow.conditions or []:
            condition_validation = self.validate_workflow_condition(condition)
            errors.extend(condition_validation.errors or [])

        for action in workflow.actions or []:
            action_validation = self.validate_workflow_action(action)
            errors.extend(action_validation.errors or [])

        return WorkflowValidationResponse(
            is_valid=not errors,
            errors=errors or None,
        )

    @staticmethod
    def _validate_trigger_contradictions(
        triggers: Sequence[WorkflowTriggerPayloadUnion],
    ) -> list[str]:
        """Find pairs of triggers that can cause the same workflow occurrence."""
        errors: list[str] = []

        # Triggers are OR-connected, so compare every unique pair. Comparing
        # only adjacent triggers would miss overlaps when another trigger type
        # appears between two related triggers.
        for first_index, first in enumerate(triggers):
            for second_index in range(first_index + 1, len(triggers)):
                second = triggers[second_index]
                contradicts = False

                # Two event triggers overlap only when they listen for the
                # exact same event name. Different event names are independent.
                if isinstance(first, WorkflowTriggerEventPayload) and isinstance(
                    second, WorkflowTriggerEventPayload
                ):
                    contradicts = first.event == second.event
                elif isinstance(first, WorkflowTriggerTimePayload) and isinstance(
                    second, WorkflowTriggerTimePayload
                ):
                    # Field validation owns malformed cron errors. Only pass
                    # valid expressions to schedules_overlap(), whose parser
                    # can therefore assume all five fields are well formed.
                    if not WorkflowTriggerTime.validate_payload(
                        first.model_dump()
                    ) and not WorkflowTriggerTime.validate_payload(second.model_dump()):
                        contradicts = WorkflowTriggerTime.schedules_overlap(
                            first.cron_schedule_expression,
                            second.cron_schedule_expression,
                        )

                if contradicts:
                    # Use one-based positions so the API error points directly
                    # to the trigger numbers displayed in the workflow editor.
                    errors.append(
                        "Workflow triggers "
                        f"{first_index + 1} and {second_index + 1} overlap"
                    )
        return errors

    def validate_workflow_trigger(
        self, workflow_trigger: WorkflowTriggerPayloadUnion
    ) -> WorkflowValidationResponse:
        return self._validate_payload(workflow_trigger, self._TRIGGER_TYPES, "trigger")

    def validate_workflow_condition(
        self, workflow_condition: WorkflowConditionPayload
    ) -> WorkflowValidationResponse:
        try:
            WorkflowCondition(
                expression=workflow_condition.expression,
                logical_operation=workflow_condition.logical_operation,
            )
        except ValueError as exception:
            return WorkflowValidationResponse(is_valid=False, errors=[str(exception)])
        return WorkflowValidationResponse()

    def validate_workflow_action(
        self, workflow_action: WorkflowActionPayloadUnion
    ) -> WorkflowValidationResponse:
        return self._validate_payload(workflow_action, self._ACTION_TYPES, "action")

    @staticmethod
    def _validation_result(errors: list[str]) -> WorkflowValidationResponse:
        return WorkflowValidationResponse(is_valid=not errors, errors=errors or None)

    @staticmethod
    def _validate_payload(
        payload: Any, item_types: dict[str, type], label: str
    ) -> WorkflowValidationResponse:
        payload_type = getattr(payload, "type", None)
        item_type = item_types.get(payload_type)
        if item_type is None:
            return WorkflowValidationResponse(
                is_valid=False,
                errors=[f"Unsupported workflow {label} type: {payload_type!r}"],
            )

        errors = item_type.validate_payload(payload.model_dump())
        return WorkflowProvider._validation_result(errors)
