from typing import Annotated

from fastapi import Depends, HTTPException, Request

from perseus.datamanager import (
    ComputeProject,
    DatabaseManager,
    Person,
    Project,
    UserInvitation,
)
from perseus.logger import development_logger
from perseus.model import EmptyResponse
from perseus.model.andromeda.project.invitations import (
    InviteUserPayload,
    UserInvitationListResponse,
    UserInvitationResponse,
)
from perseus.model.andromeda.project.users import AcceptInvitationPayload
from perseus.security import get_user_from_headers
from perseus.services.Andromeda.invitations import (
    InvitationExpiredError,
    InvitationManager,
)
from perseus.services.Andromeda.invitations.database import (
    DatabaseInvitationManager,
)
from perseus.services.Andromeda.users import UserManager
from perseus.services.Andromeda.users.database import (
    DatabaseUserManager,
)

from . import router
from .permissions import require_user_management


def get_manager() -> InvitationManager:
    return DatabaseInvitationManager()


def get_user_manager() -> UserManager:
    return DatabaseUserManager()


def get_project(project_oid: str) -> Project:
    project = DatabaseManager().get_item(Project, oid=project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


def get_invitation(invitation_oid: str) -> UserInvitation:
    invitation = DatabaseManager().get_item(UserInvitation, oid=invitation_oid)
    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")

    return invitation


def get_compute_project(project: Project, compute_project_id: str) -> ComputeProject:
    for compute_project in project.compute_projects:
        if compute_project.compute_project_id == compute_project_id:
            return compute_project

    raise HTTPException(status_code=404, detail="Compute project not found")


def is_part_of_project(project: Project, person: Person) -> bool:
    return person.db_id in [p.db_id for p in get_user_manager().find_by(project)]


def is_pi_or_pc(project: Project, current_user: Person) -> bool:
    return str(current_user.db_id) in {
        project.principal_investigator_id,
        project.person_of_contact_id,
    }


@router.get(
    "/{project_oid}/invites",
    response_model=UserInvitationListResponse,
    summary="Get all open invitations for an Andromeda project",
)
def get(
    request: Request,
    project_oid: str,
    manager: Annotated[InvitationManager, Depends(get_manager)],
) -> UserInvitationListResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)

    if not is_pi_or_pc(project, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    return UserInvitationListResponse(
        items=[
            UserInvitationResponse(
                _id=str(invitation.db_id),
                email=invitation.email,
                compute_project=invitation.compute_project_id,
                created=invitation.created,
            )
            for invitation in manager.find_by(project=project)
        ]
    )


@router.post(
    "/{project_oid}/invites",
    response_model=EmptyResponse,
    summary="Invite a user to an Andromeda compute project",
)
def invite(
    request: Request,
    project_oid: str,
    payload: InviteUserPayload,
    manager: Annotated[InvitationManager, Depends(get_manager)],
    user_manager: Annotated[UserManager, Depends(get_user_manager)],
) -> EmptyResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)
    compute_project = get_compute_project(project, payload.compute_project_id)

    if not is_pi_or_pc(project, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    require_user_management(project)

    email = payload.email.strip().lower()
    known_emails = [
        person.email.strip().lower() for person in user_manager.find_by(project)
    ]

    if email in known_emails:
        raise HTTPException(
            status_code=400,
            detail="Person is already known to project",
        )

    try:
        manager.invite(
            project=project,
            compute_project=compute_project,
            email=email,
            current_user=current_user,
        )
    except Exception as e:
        development_logger.exception(e)
        raise HTTPException(
            status_code=500,
            detail="An unknown error occurred while creating the invitation",
        )

    return EmptyResponse()


@router.post(
    "/{project_oid}/invites/accept",
    response_model=EmptyResponse,
    summary="Accept an invitation to an Andromeda compute project",
)
def accept(
    request: Request,
    project_oid: str,
    payload: AcceptInvitationPayload,
    manager: Annotated[InvitationManager, Depends(get_manager)],
) -> EmptyResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)
    invitation = get_invitation(payload.invitation_id)
    compute_project = get_compute_project(project, invitation.compute_project_id)
    token = payload.token

    if invitation.project_oid != str(project.db_id):
        raise HTTPException(status_code=404, detail="Invitation not found")

    if invitation.token != token:
        raise HTTPException(status_code=403, detail="Invalid invitation token")

    if current_user.email.lower() != invitation.email.lower():
        raise HTTPException(status_code=403, detail="Forbidden")

    require_user_management(project)

    if str(current_user.db_id) in compute_project.member_ids:
        raise HTTPException(
            status_code=400, detail="Person is already a compute project member"
        )

    try:
        manager.accept(
            project=project,
            compute_project=compute_project,
            invitation=invitation,
            token=token,
            current_user=current_user,
        )
    except InvitationExpiredError:
        raise HTTPException(status_code=400, detail="Invitation expired")
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unknown error occurred while accepting the invitation",
        )

    return EmptyResponse()
