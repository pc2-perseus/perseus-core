from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from urllib.parse import urlencode

import perseus.config as config
from perseus.datamanager import (
    ComputeProject,
    DatabaseManager,
    Person,
    Project,
    UserInvitation,
)
from perseus.services.Andromeda.users.database import (
    DatabaseUserManager,
)
from perseus.utils import send_html_template_mail

from .base import InvitationExpiredError, InvitationManager

INVITATION_TTL = timedelta(hours=72)
INVITATION_RETENTION = timedelta(days=10)


class DatabaseInvitationManager(InvitationManager):
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.user_manager = DatabaseUserManager()

    def find_by(self, project: Project) -> list[UserInvitation]:
        invitations = self.db_manager.get_items(
            UserInvitation,
            search_filter={"project_oid": str(project.db_id)},
            sort_by={"created": -1},
        )

        return [] if invitations is None else invitations

    def invite(
        self,
        project: Project,
        compute_project: ComputeProject,
        email: str,
        current_user: Person,
    ) -> None:
        if config.ANDROMEDA_URL is None:
            raise Exception("Andromeda URL is not configured")

        existing_invitations = (
            self.db_manager.get_items(
                UserInvitation,
                search_filter={
                    "email": email,
                    "project_oid": str(project.db_id),
                    "compute_project_id": compute_project.compute_project_id,
                },
            )
            or []
        )
        for invitation in existing_invitations:
            self._delete_invitation(invitation)

        invitation = UserInvitation(
            email=email,
            created=datetime.now(tz=UTC),
            project_oid=str(project.db_id),
            compute_project_id=compute_project.compute_project_id,
            token=token_urlsafe(32),
        )

        if self.db_manager.add_item(invitation) is None:
            raise Exception("Could not create invitation")

        accept_url = (
            f"{config.ANDROMEDA_URL.rstrip('/')}/my-projects/{project.db_id}/invitation/{invitation.db_id}?"
            f"{urlencode({'token': invitation.token})}"
        )

        send_html_template_mail(
            to=email,
            subject=f"Invitation to compute project {invitation.compute_project_id}",
            content=(
                "You have been invited to the compute project "
                f"<b style='white-space: nowrap;'>{invitation.compute_project_id}</b>. "
                "Please click the link below to accept the invitation "
                "(only available for 72 hours):"
            ),
            cta_button_text="Accept invitation",
            cta_button_url=accept_url,
        )

    def accept(
        self,
        project: Project,
        compute_project: ComputeProject,
        invitation: UserInvitation,
        token: str,
        current_user: Person,
    ) -> None:
        if invitation.created < datetime.now(tz=UTC) - INVITATION_TTL:
            raise InvitationExpiredError("Invitation expired")

        compute_project.member_ids.append(str(current_user.db_id))

        self._save_project(project)
        self._delete_invitation(invitation)

    def delete_old(self) -> None:
        threshold = datetime.now(tz=UTC) - INVITATION_RETENTION
        invitations = self.db_manager.get_items(
            UserInvitation, search_filter={"created": {"$lt": threshold.isoformat()}}
        )
        if invitations is None:
            return

        for invitation in invitations:
            self._delete_invitation(invitation)

    def _save_project(self, project: Project) -> None:
        if self.db_manager.add_item(project) is None:
            raise Exception("Could not update project")

    def _delete_invitation(self, invitation: UserInvitation) -> None:
        if not self.db_manager.delete_item(invitation):
            raise Exception("Could not delete invitation")
