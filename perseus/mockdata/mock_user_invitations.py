from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import DatabaseManager, Project, UserInvitation


def mock_user_invitations():
    db_manager = DatabaseManager()

    invitation_count = 2 if DEMO_REDUCED_MOCK_DATA else 4

    all_projects = (
        db_manager.get_items(
            Project,
            size=invitation_count,
        )
        or []
    )

    project_compute_pairs = [
        (project, compute_project)
        for project in all_projects
        for compute_project in project.compute_projects
    ]

    if not project_compute_pairs:
        return

    now = datetime.now(tz=UTC)

    invitation_emails = [
        "invited.user@example.com",
        "researcher@example.com",
        "project.member@example.com",
        "external.user@example.com",
    ]

    invitation_count = min(invitation_count, len(project_compute_pairs))

    for index in range(invitation_count):
        project, compute_project = project_compute_pairs[index]

        db_manager.add_item(
            UserInvitation(
                email=invitation_emails[index],
                created=now - timedelta(hours=index),
                project_oid=str(project.db_id),
                compute_project_id=compute_project.compute_project_id,
                token=token_urlsafe(32),
            )
        )
