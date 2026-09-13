from perseus.datamanager import DatabaseManager
from perseus.datamanager.ProjectWorkflow import Workflow, WorkflowPayload
from perseus.datamanager.ProjectWorkflow.Action import (
    WorkflowAction,
    WorkflowActionEventTriggerPayload,
    WorkflowActionSendEmailPayload,
)
from perseus.datamanager.ProjectWorkflow.Trigger import (
    WorkflowTrigger,
    WorkflowTriggerEventPayload,
    WorkflowTriggerTimePayload,
)
from perseus.datamanager.ProjectWorkflow.WorkflowCondition import WorkflowCondition
from perseus.services.project_workflow.subscription.database import (
    DatabaseWorkflowSubscriptionProvider,
)
from perseus.services.project_workflow.workflow.base import WorkflowProvider


class DatabaseWorkflowProvider(WorkflowProvider):
    _db_manager: DatabaseManager

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager

    def get_all_workflows(self) -> list[Workflow]:
        return self._db_manager.get_items(Workflow) or []

    def get_workflow(self, workflow_id: str) -> Workflow | None:
        return self._db_manager.get_item(Workflow, oid=workflow_id)

    def create_workflow(self, workflow: WorkflowPayload) -> Workflow:
        workflow_item = self._to_workflow(workflow)
        if self._db_manager.add_item(workflow_item) is None:
            raise RuntimeError("Could not save workflow")
        return workflow_item

    def update_workflow(self, workflow_id: str, workflow: WorkflowPayload) -> Workflow:
        existing = self.get_workflow(workflow_id)
        if existing is None:
            raise ValueError(f"Workflow '{workflow_id}' not found")

        updated = self._to_workflow(workflow)
        updated._id = existing._id
        if self._db_manager.add_item(updated) is None:
            raise RuntimeError("Could not update workflow")
        return updated

    def delete_workflow(self, workflow_id: str) -> bool:
        workflow = self.get_workflow(workflow_id)
        if workflow is None:
            return False

        if self._db_manager.delete_item(workflow) is not True:
            return False

        subscription_provider = DatabaseWorkflowSubscriptionProvider(self._db_manager)
        for subscription in subscription_provider.get_subscriptions_for_workflow(
            workflow_id
        ):
            self._db_manager.delete_item(subscription)

        return True

    @staticmethod
    def _to_workflow(payload: WorkflowPayload) -> Workflow:
        return Workflow(
            name=payload.name,
            description=payload.description,
            tags=list(payload.tags),
            cooldown=payload.cooldown,
            repetitions=payload.repetitions,
            triggers=[
                DatabaseWorkflowProvider._to_trigger(trigger)
                for trigger in payload.triggers
            ],
            conditions=(
                [
                    WorkflowCondition(
                        expression=condition.expression,
                        logical_operation=condition.logical_operation,
                    )
                    for condition in payload.conditions
                ]
                if payload.conditions is not None
                else None
            ),
            actions=(
                [
                    DatabaseWorkflowProvider._to_action(action)
                    for action in payload.actions
                ]
                if payload.actions is not None
                else None
            ),
        )

    @staticmethod
    def _to_trigger(
        payload: WorkflowTriggerTimePayload | WorkflowTriggerEventPayload,
    ) -> WorkflowTrigger:
        return DatabaseWorkflowProvider._to_item(
            payload, DatabaseWorkflowProvider._TRIGGER_TYPES, WorkflowTrigger
        )

    @staticmethod
    def _to_action(
        payload: WorkflowActionSendEmailPayload | WorkflowActionEventTriggerPayload,
    ) -> WorkflowAction:
        return DatabaseWorkflowProvider._to_item(
            payload, DatabaseWorkflowProvider._ACTION_TYPES, WorkflowAction
        )

    @staticmethod
    def _to_item(payload, item_types: dict[str, type], expected_base: type):
        item_type = item_types.get(payload.type)
        if item_type is None or not issubclass(item_type, expected_base):
            raise TypeError(
                f"Unsupported {expected_base.__name__} type: {payload.type!r}"
            )

        return item_type(**payload.model_dump(exclude={"type"}))
