from dependency_injector.wiring import Provide, inject

from perseus.datamanager import DatabaseManager
from perseus.datamanager.ProjectWorkflow import WorkflowExecution, WorkflowSubscription
from perseus.services.project_workflow.execution.base import WorkflowExecutionProvider


class DatabaseWorkflowExecutionProvider(WorkflowExecutionProvider):
    _db_manager: DatabaseManager

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager

    def get_executions(self) -> list[WorkflowExecution]:
        return self._db_manager.get_items(WorkflowExecution) or []

    def get_executions_for_project(
        self, project_id: str, page_size: int = 25, page_number: int = 1
    ) -> list[WorkflowExecution]:
        return (
            self._db_manager.get_items(
                WorkflowExecution,
                search_filter={"project_oid": project_id},
                page=page_number,
                size=page_size,
            )
            or []
        )

    def get_executions_for_subscription(
        self, subscription_id: str
    ) -> list[WorkflowExecution]:
        subscription = self._db_manager.get_item(
            WorkflowSubscription, oid=subscription_id
        )
        if subscription is None:
            return []

        return (
            self._db_manager.get_items(
                WorkflowExecution,
                search_filter={
                    "project_oid": subscription.project_oid,
                    "workflow_oid": subscription.workflow_oid,
                },
            )
            or []
        )

    def get_number_of_executions_for_subscription(
        self, project_oid: str, workflow_oid: str
    ) -> int:
        return (
            self._db_manager.count_items(
                WorkflowExecution,
                search_filter={
                    "project_oid": project_oid,
                    "workflow_oid": workflow_oid,
                },
            )
            or 0
        )

    def get_last_execution(
        self, project_oid: str, workflow_oid: str
    ) -> WorkflowExecution | None:
        executions = self._db_manager.get_items(
            WorkflowExecution,
            search_filter={"project_oid": project_oid, "workflow_oid": workflow_oid},
            sort_by={"executed": -1},
            page=1,
            size=1,
        )
        return executions[0] if executions else None

    def create_execution(self, execution: WorkflowExecution) -> WorkflowExecution:
        if self._db_manager.add_item(execution) is None:
            raise RuntimeError("Could not save workflow execution")
        return execution

    def update_execution(self, execution: WorkflowExecution) -> WorkflowExecution:
        if self._db_manager.add_item(execution) is None:
            raise RuntimeError("Could not update workflow execution")
        return execution
