from abc import ABC

from perseus.datamanager import Project

from .BaseState import BaseState
from .Task import Task


class PushState(BaseState, ABC):
    @classmethod
    def get_tasks(cls, **kwargs) -> list[Task]:
        return []

    @classmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        pass

    @classmethod
    def push_projects(cls):
        """
        Pushes all projects within the state to the next one.
        """
        projects = cls.get_state_projects()
        for project in projects:
            cls.trigger_event(project, comment="Auto-Push", by="PERSEUS")
