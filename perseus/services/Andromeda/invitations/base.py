from abc import ABC, abstractmethod

from perseus.datamanager import ComputeProject, Person, Project, UserInvitation


class InvitationExpiredError(Exception):
    pass


class InvitationManager(ABC):
    @abstractmethod
    def find_by(self, project: Project) -> list[UserInvitation]:
        pass

    @abstractmethod
    def invite(
        self,
        project: Project,
        compute_project: ComputeProject,
        email: str,
        current_user: Person,
    ) -> None:
        pass

    @abstractmethod
    def accept(
        self,
        project: Project,
        compute_project: ComputeProject,
        invitation: UserInvitation,
        token: str,
        current_user: Person,
    ) -> None:
        pass

    @abstractmethod
    def delete_old(self) -> None:
        pass
