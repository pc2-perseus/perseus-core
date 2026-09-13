from dependency_injector.wiring import Provide, inject

from perseus.datamanager import DatabaseManager
from perseus.datamanager.ProjectWorkflow import (
    WorkflowSubscription,
    WorkflowSubscriptionPayload,
)
from perseus.services.project_workflow.subscription.base import (
    WorkflowSubscriptionProvider,
)


class DatabaseWorkflowSubscriptionProvider(WorkflowSubscriptionProvider):
    _db_manager: DatabaseManager

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager

    def get_subscriptions(self) -> list[WorkflowSubscription]:
        return self._db_manager.get_items(WorkflowSubscription) or []

    def get_subscriptions_for_project(
        self, project_id: str, page_size: int = 25, page_number: int = 1
    ) -> list[WorkflowSubscription]:
        return (
            self._db_manager.get_items(
                WorkflowSubscription,
                search_filter={"project_oid": project_id},
                page=page_number,
                size=page_size,
            )
            or []
        )

    def get_subscriptions_for_workflow(
        self, workflow_oid: str
    ) -> list[WorkflowSubscription]:
        return (
            self._db_manager.get_items(
                WorkflowSubscription,
                search_filter={"workflow_oid": workflow_oid},
            )
            or []
        )

    def create_subscription(
        self, subscription: WorkflowSubscriptionPayload
    ) -> WorkflowSubscription:
        subscription_item = self._to_subscription(subscription)
        if self._db_manager.add_item(subscription_item) is None:
            raise RuntimeError("Could not save workflow subscription")
        return subscription_item

    def update_subscription(
        self, subscription_id: str, subscription: WorkflowSubscriptionPayload
    ) -> WorkflowSubscription:
        existing = self._db_manager.get_item(WorkflowSubscription, oid=subscription_id)
        if existing is None:
            raise ValueError(f"Workflow subscription '{subscription_id}' not found")

        subscription_item = self._to_subscription(subscription)
        subscription_item._id = existing._id
        if self._db_manager.add_item(subscription_item) is None:
            raise RuntimeError("Could not update workflow subscription")
        return subscription_item

    def delete_subscription(self, subscription_id: str) -> bool:
        subscription = self._db_manager.get_item(
            WorkflowSubscription, oid=subscription_id
        )
        if subscription is None:
            return False
        return self._db_manager.delete_item(subscription) is True

    @staticmethod
    def _to_subscription(
        payload: WorkflowSubscriptionPayload,
    ) -> WorkflowSubscription:
        return WorkflowSubscription(
            project_oid=payload.project_oid,
            workflow_oid=payload.workflow_oid,
            enabled=payload.enabled,
            start=payload.start,
            end=payload.end,
        )
