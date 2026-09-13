from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from perseus.datamanager import DatabaseItem


@dataclass(kw_only=True)
class WorkflowSubscription(DatabaseItem):
    """
    Represents a subscription to a workflow within a specific project.

    This class models the association of a workflow to a project, allowing
    specification of the subscription state (enabled or disabled) as well as
    optional start and end dates for the subscription period.

    :ivar project_oid: The unique identifier of the project associated with
        the workflow subscription.
    :type project_oid: str
    :ivar workflow_oid: The unique identifier of the workflow being subscribed to.
    :type workflow_oid: str
    :ivar enabled: Indicates whether the subscription is currently enabled.
    :type enabled: bool
    :ivar start: The optional start datetime of the subscription. If not provided,
        the subscription starts immediately.
    :type start: datetime | None
    :ivar end: The optional end datetime of the subscription. If not provided,
        the subscription does not have a specific end time.
    :type end: datetime | None
    """

    project_oid: str = field(metadata={"db": {"index": True}})
    workflow_oid: str = field(metadata={"db": {"index": True}})
    enabled: bool
    start: datetime | None = None
    end: datetime | None = None

    def db_repr(self):
        data: dict[str, Any] = self.__dict__.copy()

        if self.start is not None:
            data["start"] = self.start.isoformat()

        if self.end is not None:
            data["end"] = self.end.isoformat()

        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["start"] = (
            datetime.fromisoformat(kwargs["start"])
            if "start" in kwargs and kwargs["start"] is not None
            else None
        )

        kwargs["end"] = (
            datetime.fromisoformat(kwargs["end"])
            if "end" in kwargs and kwargs["end"] is not None
            else None
        )

        return WorkflowSubscription(**kwargs)


class WorkflowSubscriptionPayload(BaseModel):
    project_oid: str
    workflow_oid: str
    enabled: bool
    start: datetime | None = None
    end: datetime | None = None


class WorkflowSubscriptionResponse(WorkflowSubscriptionPayload):
    oid: str | None = Field(default=None, alias="_id")
    number_of_executions: int = 0


class WorkflowSubscriptionListResponse(BaseModel):
    subscriptions: list[WorkflowSubscriptionResponse] = Field(default_factory=list)
