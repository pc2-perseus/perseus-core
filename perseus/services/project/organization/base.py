from abc import ABC, abstractmethod

from perseus.datamanager import Project


class OrganizationNameProvider(ABC):
    @abstractmethod
    def get_name(self, project: Project) -> str | None:
        pass
