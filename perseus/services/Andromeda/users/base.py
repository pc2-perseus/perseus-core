from abc import ABC, abstractmethod

from perseus.datamanager import ComputeProject, Person, Project


class UserManager(ABC):
    @abstractmethod
    def find_by(self, project: Project) -> list[Person]:
        pass

    @abstractmethod
    def add(
        self,
        project: Project,
        compute_project: ComputeProject,
        person: Person,
        current_user: Person,
    ) -> None:
        pass

    @abstractmethod
    def remove(
        self,
        project: Project,
        compute_project: ComputeProject,
        person: Person,
        current_user: Person,
    ) -> None:
        pass

    @abstractmethod
    def make_pc(self, project: Project, person: Person, current_user: Person) -> None:
        pass
