from abc import ABC, abstractmethod

from perseus.datamanager import Project


class PublicProjectManager(ABC):
    @abstractmethod
    def find_by(
        self,
        *,
        page: int,
        limit: int,
        search: str | None = None,
        project_types: list[str] | None = None,
        scientific_fields: list[str] | None = None,
    ) -> tuple[list[Project], int]:
        pass

    @abstractmethod
    def find(self, project_oid: str) -> Project | None:
        pass
