from abc import ABC, abstractmethod

from perseus.datamanager.ProjectWorkflow import WorkflowExecution


class WorkflowExecutionProvider(ABC):
    @abstractmethod
    def get_executions(self) -> list[WorkflowExecution]:
        pass

    @abstractmethod
    def get_executions_for_project(
        self, project_id: str, page_size: int = 25, page_number: int = 1
    ) -> list[WorkflowExecution]:
        pass

    @abstractmethod
    def get_executions_for_subscription(
        self, subscription_id: str
    ) -> list[WorkflowExecution]:
        pass

    @abstractmethod
    def get_number_of_executions_for_subscription(
        self, project_oid: str, workflow_oid: str
    ) -> int:
        pass

    @abstractmethod
    def get_last_execution(
        self, project_oid: str, workflow_oid: str
    ) -> WorkflowExecution | None:
        pass

    @abstractmethod
    def create_execution(self, execution: WorkflowExecution) -> WorkflowExecution:
        pass

    @abstractmethod
    def update_execution(self, execution: WorkflowExecution) -> WorkflowExecution:
        pass
