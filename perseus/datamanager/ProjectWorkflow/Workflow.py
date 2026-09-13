from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from dependency_injector.wiring import Provide, inject
from pydantic import BaseModel, Field

from perseus.datamanager import DatabaseItem, DatabaseManager, Project
from perseus.datamanager.ProjectWorkflow.Action import (
    WORKFLOW_ACTION_TYPES,
    WorkflowAction,
    WorkflowActionEventTrigger,
    WorkflowActionPayloadUnion,
    WorkflowActionResponseUnion,
    WorkflowActionSendEmail,
)
from perseus.datamanager.ProjectWorkflow.ConditionContext import ConditionContext
from perseus.datamanager.ProjectWorkflow.evaluate_conditions import evaluate_conditions
from perseus.datamanager.ProjectWorkflow.Trigger import (
    WORKFLOW_TRIGGER_TYPES,
    WorkflowTrigger,
    WorkflowTriggerEvent,
    WorkflowTriggerPayloadUnion,
    WorkflowTriggerResponseUnion,
    WorkflowTriggerTime,
)
from perseus.datamanager.ProjectWorkflow.WorkflowCondition import (
    WorkflowCondition,
    WorkflowConditionPayload,
    WorkflowConditionResponse,
)


@dataclass(kw_only=True)
class Workflow(DatabaseItem):
    """
    Represents a configurable workflow automation system.

    This class is designed to model a workflow, including its metadata, trigger
    conditions, actions, and execution parameters. Workflows are used to automate
    operations by defining actions to execute when specific triggers and conditions
    are met. It supports optional cooldown periods and a limit on repetitions.

    :ivar name: The name of the workflow.
    :type name: str
    :ivar description: A detailed description of the workflow and its purpose.
    :type description: str
    :ivar tags: A list of tags associated with the workflow for categorization or
        identification.
    :type tags: list[str]
    :ivar triggers: A collection of triggers that initiate the workflow.
    :type triggers: list[WorkflowTrigger]
    :ivar conditions: Optional conditions defining when the workflow should
        execute. If None, the workflow executes whenever a trigger is met.
    :type conditions: list[WorkflowCondition] | None
    :ivar actions: A list of actions to perform when the workflow is executed.
        If None, no actions are defined.
    :type actions: list[WorkflowAction] | None
    :ivar cooldown: An optional cooldown period in seconds during which the
        workflow cannot be executed again after a previous execution.
    :type cooldown: int
    :ivar repetitions: The optional maximum number of times the workflow can
        execute. If None, the workflow has no repetition limit.
    :type repetitions: int | None
    """

    name: str
    description: str
    tags: list[str]
    triggers: list[WorkflowTrigger]
    conditions: list[WorkflowCondition] | None = None
    actions: list[WorkflowAction] | None = None
    cooldown: int = 0
    repetitions: int | None = None

    def db_repr(self) -> dict:
        data = super().db_repr().copy()
        data["triggers"] = [
            {**trigger.db_repr(), "type": trigger.TYPE} for trigger in self.triggers
        ]
        data["conditions"] = (
            [condition.db_repr() for condition in self.conditions]
            if self.conditions is not None
            else None
        )
        data["actions"] = (
            [{**action.db_repr(), "type": action.TYPE} for action in self.actions]
            if self.actions is not None
            else None
        )
        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["triggers"] = [
            Workflow._load_trigger(trigger) for trigger in kwargs["triggers"]
        ]
        if kwargs.get("conditions") is not None:
            kwargs["conditions"] = [
                WorkflowCondition(**condition) for condition in kwargs["conditions"]
            ]
        if kwargs.get("actions") is not None:
            kwargs["actions"] = [
                Workflow._load_action(action) for action in kwargs["actions"]
            ]
        return cls(**kwargs)

    @staticmethod
    def _load_trigger(trigger: dict) -> WorkflowTrigger:
        trigger = dict(trigger)
        trigger_type = trigger.pop("type", None)

        # get class for trigger, fails if trigger is not existing
        trigger_class = WORKFLOW_TRIGGER_TYPES.get(trigger_type)
        if trigger_class is None:
            raise ValueError(f"Unknown workflow trigger type: {trigger_type!r}")
        return trigger_class(**trigger)

    @staticmethod
    def _load_action(action: dict) -> WorkflowAction:
        action = dict(action)
        action_type = action.pop("type", None)

        # get class for action, fails if action is not there
        action_class = WORKFLOW_ACTION_TYPES.get(action_type)
        if action_class is None:
            raise ValueError(f"Unknown workflow action type: {action_type!r}")
        return action_class(**action)

    @inject
    def check_conditions(
        self,
        project: Project,
        db_manager: DatabaseManager = Provide["db_manager"],
        now: datetime | None = None,
    ) -> bool:
        """
        Checks whether this workflow may run for the given project.

        A workflow without conditions may always run.

        The database manager is taken from the container. A workflow is loaded
        from the database instead of being built by the container, so it cannot
        receive it through its constructor. Passing one explicitly still wins
        over the injected one.

        :param project: The project the conditions are evaluated against
        :type project: Project
        :param db_manager: The database manager used to load the items a
            condition refers to, injected from the container
        :type db_manager: DatabaseManager
        :param now: The moment the conditions are checked at, defaults to the
            current time
        :type now: datetime | None
        :return: True if all conditions are fulfilled, False otherwise
        :rtype: bool
        """
        context = ConditionContext(project, db_manager=db_manager, now=now)
        return evaluate_conditions(self.conditions, context)


# for usage in payload and response DTO objects
class WorkflowBase(BaseModel):
    name: str
    description: str
    tags: list[str]
    cooldown: int
    repetitions: int | None = None


class WorkflowPayload(WorkflowBase):
    triggers: Sequence[WorkflowTriggerPayloadUnion]
    conditions: Sequence[WorkflowConditionPayload] | None = None
    actions: Sequence[WorkflowActionPayloadUnion] | None = None


class WorkflowResponse(WorkflowBase):
    oid: str | None = Field(default=None, alias="_id")
    triggers: Sequence[WorkflowTriggerResponseUnion]
    conditions: Sequence[WorkflowConditionResponse] | None = None
    actions: Sequence[WorkflowActionResponseUnion] | None = None


class WorkflowListResponse(BaseModel):
    workflows: list[WorkflowResponse] = Field(default_factory=list)
