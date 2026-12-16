from typing import Annotated

from fastapi import Depends, HTTPException, Request

from perseus.datamanager import ComputeProject, DatabaseManager, Person, Project
from perseus.model import EmptyResponse
from perseus.model.andromeda.project.users import (
    AddUserPayload,
    MakePcPayload,
    UserDeletePayload,
    UserListResponse,
    UserResponse,
)
from perseus.security import get_user_from_headers
from perseus.services.Andromeda.users import UserManager
from perseus.services.Andromeda.users.database import (
    DatabaseUserManager,
)

from . import router
from .permissions import require_user_management


def get_manager() -> UserManager:
    return DatabaseUserManager()


def get_project(project_oid: str) -> Project:
    project = DatabaseManager().get_item(Project, oid=project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


def get_person(person_oid: str) -> Person:
    person = DatabaseManager().get_item(Person, oid=person_oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Person not found")

    return person


def get_compute_project(project: Project, compute_project_id: str) -> ComputeProject:
    for compute_project in project.compute_projects:
        if compute_project.compute_project_id == compute_project_id:
            return compute_project

    raise HTTPException(status_code=404, detail="Compute project not found")


def is_pi_or_pc(project: Project, current_user: Person) -> bool:
    return str(current_user.db_id) in {
        project.principal_investigator_id,
        project.person_of_contact_id,
    }


def is_part_of_project(project: Project, person: Person, manager: UserManager) -> bool:
    return person.db_id in [p.db_id for p in manager.find_by(project)]


@router.get(
    "/{project_oid}/users",
    response_model=UserListResponse,
    summary="Get all users known to an Andromeda project",
)
def get(
    request: Request,
    project_oid: str,
    manager: Annotated[UserManager, Depends(get_manager)],
) -> UserListResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)

    if not is_pi_or_pc(project, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    persons = manager.find_by(project)

    compute_project_ids_by_person = {
        str(person.db_id): [
            compute_project.compute_project_id
            for compute_project in project.compute_projects
            if str(person.db_id) in compute_project.member_ids
        ]
        for person in persons
    }

    return UserListResponse(
        items=[
            UserResponse(
                person_id=str(person.db_id),
                username=person.username,
                title=person.title,
                firstname=person.firstname,
                lastname=person.lastname,
                email=person.email,
                compute_project_ids=compute_project_ids_by_person[str(person.db_id)],
            )
            for person in sorted(
                persons,
                key=lambda item: (
                    item.lastname.lower(),
                    item.firstname.lower(),
                    item.email.lower(),
                ),
            )
        ]
    )


@router.post(
    "/{project_oid}/users",
    response_model=EmptyResponse,
    summary="Add a user to an Andromeda compute project",
)
def add(
    request: Request,
    project_oid: str,
    payload: AddUserPayload,
    manager: Annotated[UserManager, Depends(get_manager)],
) -> EmptyResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)
    compute_project = get_compute_project(project, payload.compute_project_id)
    person = get_person(payload.person_id)

    if not is_pi_or_pc(project, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    require_user_management(project)

    # directly adding to the compute project requires the person to be part of the project already in some way
    if not is_part_of_project(project, person, manager):
        raise HTTPException(status_code=400, detail="Person is not known to project")

    if str(person.db_id) in compute_project.member_ids:
        raise HTTPException(
            status_code=400,
            detail="Person is already a compute project member",
        )

    try:
        manager.add(
            project=project,
            compute_project=compute_project,
            person=person,
            current_user=current_user,
        )
    except:
        raise HTTPException(
            status_code=500,
            detail="An unknown error occurred while adding the user",
        )

    return EmptyResponse()


@router.delete(
    "/{project_oid}/users",
    response_model=EmptyResponse,
    summary="Remove a user from an Andromeda compute project",
)
def remove(
    request: Request,
    project_oid: str,
    payload: UserDeletePayload,
    manager: Annotated[UserManager, Depends(get_manager)],
) -> EmptyResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)
    compute_project = get_compute_project(project, payload.compute_project_id)
    person = get_person(payload.person_id)

    if not is_pi_or_pc(project, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    require_user_management(project)

    if str(person.db_id) not in compute_project.member_ids:
        raise HTTPException(
            status_code=400,
            detail="Person is not a compute project member",
        )

    try:
        manager.remove(
            project=project,
            compute_project=compute_project,
            person=person,
            current_user=current_user,
        )
    except:
        raise HTTPException(
            status_code=500,
            detail="An unknown error occurred while removing the user",
        )

    return EmptyResponse()


@router.post(
    "/{project_oid}/users/make-pc",
    response_model=EmptyResponse,
    summary="Make a known project user the person of contact",
)
def make_pc(
    request: Request,
    project_oid: str,
    payload: MakePcPayload,
    manager: Annotated[UserManager, Depends(get_manager)],
) -> EmptyResponse:
    current_user = get_user_from_headers(request.headers, throw=True)
    project = get_project(project_oid)
    person = get_person(payload.person_id)

    if str(current_user.db_id) != project.principal_investigator_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    require_user_management(project)

    if not is_part_of_project(project, person, manager):
        raise HTTPException(status_code=400, detail="Person is not known to project")

    if str(person.db_id) == project.person_of_contact_id:
        raise HTTPException(status_code=400, detail="Person is already PC")

    try:
        manager.make_pc(project=project, person=person, current_user=current_user)
    except:
        raise HTTPException(
            status_code=500,
            detail="An unknown error occurred while making the user PC",
        )

    return EmptyResponse()
