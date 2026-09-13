from abc import ABC, abstractmethod

from bson import ObjectId

from perseus.datamanager import Project, Person


class AccessControl(ABC):
    @abstractmethod
    def is_pi_pc(
        self, project: Project, person: str | ObjectId | Person | None
    ) -> bool:
        pass
