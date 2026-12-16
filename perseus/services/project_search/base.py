from abc import ABC, abstractmethod

from perseus.datamanager import Project, SearchFilter


class ProjectSearchManager(ABC):
    @abstractmethod
    def get_filters(self) -> list[SearchFilter]:
        pass

    @abstractmethod
    def get_project(
        self, project_oid: str, action: str | None = None
    ) -> Project | None:
        pass

    @abstractmethod
    def search(
        self,
        search: str | None,
        filters: dict[str, list[str | int | float | bool]],
        page: int | None = None,
        size: int | None = None,
    ) -> list[Project]:
        pass
