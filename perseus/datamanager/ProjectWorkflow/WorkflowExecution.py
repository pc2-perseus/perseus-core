from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from perseus.datamanager import DatabaseItem

ExecutionStatus = Literal["running", "success", "failed"]


@dataclass(kw_only=True)
class WorkflowExecution(DatabaseItem):
    """
    A log entry for one run of a workflow for a project.

    This is also the source of truth the engine uses to enforce
    `Workflow.cooldown` and `Workflow.repetitions`: every row - successful or
    failed - counts toward the repetition limit and starts the cooldown from
    `executed`.

    :ivar project_oid: The ObjectId of the related project.
    :type project_oid: str
    :ivar workflow_oid: The ObjectId of the executed workflow item.
    :type workflow_oid: str
    :ivar executed: When the workflow started executing.
    :type executed: datetime
    :ivar status: Whether the run is still in progress, succeeded, or failed.
        Written as "running" before the first action executes, so a crash
        mid-run still counts as an execution instead of retrying every tick.
    :type status: Literal["running", "success", "failed"]
    :ivar error: The error raised by the action that failed, if any.
    :type error: str | None
    :ivar failed_action_index: The index into `workflow.actions` of the
        action that failed, if any.
    :type failed_action_index: int | None
    """

    project_oid: str = field(metadata={"db": {"index": True}})
    workflow_oid: str = field(metadata={"db": {"index": True}})
    executed: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: ExecutionStatus = "success"
    error: str | None = None
    failed_action_index: int | None = None
    # why do we not save the subscription oid? Because the number of repetitions defined in Workflow
    # should be counted as a total sum, independent of how often a project subscripts a workflow

    def db_repr(self):
        data: dict[str, Any] = self.__dict__.copy()

        data["executed"] = self.executed.isoformat()

        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["executed"] = datetime.fromisoformat(kwargs["executed"])
        # rows written before these fields existed have none of them stored.
        kwargs.setdefault("status", "success")
        kwargs.setdefault("error", None)
        kwargs.setdefault("failed_action_index", None)
        object_id = kwargs.pop("_id", None)
        files = kwargs.pop("files", {})
        file_tags = kwargs.pop("file_tags", {})
        execution = cls(**kwargs)
        execution._id = object_id
        execution.files = files
        execution.file_tags = file_tags
        return execution


class WorkflowExecutionPayload(BaseModel):
    project_oid: str
    workflow_oid: str
    executed: datetime
    status: ExecutionStatus = "success"
    error: str | None = None
    failed_action_index: int | None = None


class WorkflowExecutionResponse(WorkflowExecutionPayload):
    oid: str | None = Field(default=None, alias="_id")


class WorkflowExecutionListResponse(BaseModel):
    executions: list[WorkflowExecutionResponse] = Field(default_factory=list)
