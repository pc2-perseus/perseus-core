from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar

from pydantic import BaseModel

from perseus.datamanager import DatabaseItem, Project

if TYPE_CHECKING:
    from perseus.datamanager.ProjectWorkflow import Workflow


@dataclass(kw_only=True)
class WorkflowAction(DatabaseItem, ABC):
    # The action name/type persisted with the action so that
    # Workflow.load() can resolve the concrete class without inspecting
    # which fields happen to be present. Every concrete subclass must set
    # this to the same value as its payload/response `type` literal.
    TYPE: ClassVar[str]

    @abstractmethod
    def run(self, project: Project, workflow: "Workflow"):
        pass

    @abstractmethod
    def get_response(self) -> WorkflowActionResponse:
        """
        Provides an abstract method for generating a response using the `BaseModel` type.

        This method is intended to be implemented by subclasses and must return an instance
        of `BaseModel` containing the desired response data.

        :raises NotImplementedError: If the method is not implemented by a subclass.

        :return: An instance of `BaseModel` containing the generated or processed response.
        :rtype: BaseModel
        """

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> list[str]:
        """Return semantic validation errors for an action payload."""
        return []


class WorkflowActionPayload(BaseModel, ABC):
    pass


class WorkflowActionResponse(WorkflowActionPayload):
    id: str
