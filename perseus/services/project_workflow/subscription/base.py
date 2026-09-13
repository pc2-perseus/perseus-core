from abc import ABC, abstractmethod

from perseus.datamanager.ProjectWorkflow import (
    WorkflowSubscription,
    WorkflowSubscriptionPayload,
)


class WorkflowSubscriptionProvider(ABC):
    @abstractmethod
    def get_subscriptions(self) -> list[WorkflowSubscription]:
        pass

    @abstractmethod
    def get_subscriptions_for_project(
        self, project_id: str, page_size: int = 25, page_number: int = 1
    ) -> list[WorkflowSubscription]:
        pass

    @abstractmethod
    def get_subscriptions_for_workflow(
        self, workflow_oid: str
    ) -> list[WorkflowSubscription]:
        pass

    @abstractmethod
    def create_subscription(
        self, subscription: WorkflowSubscriptionPayload
    ) -> WorkflowSubscription:
        pass

    @abstractmethod
    def update_subscription(
        self, subscription_id: str, subscription: WorkflowSubscriptionPayload
    ) -> WorkflowSubscription:
        pass

    @abstractmethod
    def delete_subscription(self, subscription_id: str) -> bool:
        pass
