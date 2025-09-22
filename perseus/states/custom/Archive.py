from perseus.datamanager import Project
from perseus.security import CoreRoleName

from ..BaseState import BaseState
from ..Task import Task


class Archive(BaseState):
    @classmethod
    def initialize(cls):
        Archive.add_permission(CoreRoleName.OWNER)

    @classmethod
    def get_tasks(cls, **kwargs) -> list[Task]:
        return []

    @classmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        pass
