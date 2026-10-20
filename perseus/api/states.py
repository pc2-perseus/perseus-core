import inspect
from typing import Annotated
from fastapi import APIRouter, Body, Cookie, Request, Response, status

import perseus.states
from perseus.datamanager import DatabaseManager, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.model.states import AssignedTaskListResponse, AssignedTaskResponse
from perseus.security import (
    CoreRoleName,
    get_token_username,
    get_user_roles,
)

states_router: APIRouter = APIRouter()


@states_router.get(
    "/tasks/assigned",
    response_model=AssignedTaskListResponse,
    responses={status.HTTP_403_FORBIDDEN: {"description": "Forbidden"}},
    summary="Fetches all tasks assigned to the current user",
    tags=["States"],
)
async def get_assigned_tasks(
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Fetches all tasks assigned to the currently logged-in user.
    """
    token_username = get_token_username(session)
    if token_username is None:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {}
    all_tasks = []

    for item in inspect.getmembers(perseus.states, inspect.isclass):
        if (
            issubclass(item[1], perseus.states.BaseState)
            and not item[0] == perseus.states.BaseState.__name__
        ):
            for task in item[1].get_tasks(include_form=False):
                if task.assignee != token_username:
                    continue
                all_tasks.append(
                    AssignedTaskResponse(
                        id=task.id,
                        state_id=item[0],
                        title=task.title,
                        project_id=task.project_id,
                        project_type=task.project_type,
                        assignee=task.assignee,
                        created=task.created,
                        due=task.due,
                    )
                )

    return {"tasks": all_tasks}


tasks_documentation = EndpointDocumentation(
    "/tasks/{state_id}", "Fetches tasks for a particular state"
)
tasks_documentation.add_response(
    status.HTTP_200_OK,
    "Tasks were fetched successfully",
    [
        EndpointDocumentationProperty(
            "tasks",
            EndpointDocumentationPropertyType.ARRAY,
            items=EndpointDocumentationProperty(
                "items",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "title", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "project_id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "assignee",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "form", EndpointDocumentationPropertyType.OBJECT
                    ),
                    EndpointDocumentationProperty(
                        "created", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "due", EndpointDocumentationPropertyType.STRING
                    ),
                ],
            ),
        )
    ],
    example={
        "tasks": [
            {
                "title": "Formal Review for project by Prof. Dr. Example",
                "project_id": "663a233d783646caf92aea8d",
                "assignee": None,
                "form": {},
                "created": "2024-05-07T13:13:15.860252+00:00",
                "due": "2024-05-08T13:13:15.860257+00:00",
            },
            {
                "title": "Technical Review for project XYZ",
                "project_id": "663a233d783646caf92a467f8",
                "assignee": "example-user",
                "form": {},
                "created": "2024-05-07T13:13:15.860252+00:00",
                "due": "2024-05-08T13:13:15.860257+00:00",
            },
        ]
    },
)
tasks_documentation.add_response(status.HTTP_404_NOT_FOUND, "Could not find state")


@states_router.get(
    "/tasks/{state_id}", openapi_extra=tasks_documentation.to_openapi(), tags=["States"]
)
async def get_tasks(state_id: str, response: Response):
    """
    Fetches open tasks for a particular state.
    """
    inspect.getmembers(perseus.states, inspect.isclass)
    for item in inspect.getmembers(perseus.states, inspect.isclass):
        if (
            issubclass(item[1], perseus.states.BaseState)
            and not item[0] == perseus.states.BaseState.__name__
            and item[0] == state_id
        ):
            all_tasks = []
            for task in item[1].get_tasks(include_form=False):
                task_dict = task.to_dict()
                task_dict["form"] = None
                all_tasks.append(task_dict)
            return {"tasks": all_tasks}
    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


single_tasks_documentation = EndpointDocumentation(
    "/tasks/{state_id}/{project_id}/{task_id}", "Fetches a specific task"
)
single_tasks_documentation.add_response(
    status.HTTP_200_OK,
    "Task was fetched successfully",
    [
        EndpointDocumentationProperty("id", EndpointDocumentationPropertyType.STRING),
        EndpointDocumentationProperty(
            "title", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty(
            "project_id", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty(
            "assignee",
            EndpointDocumentationPropertyType.STRING,
            EndpointDocumentationPropertyType.NULL,
        ),
        EndpointDocumentationProperty("form", EndpointDocumentationPropertyType.OBJECT),
        EndpointDocumentationProperty(
            "created", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty("due", EndpointDocumentationPropertyType.STRING),
    ],
    example={
        "title": "Technical Review for project XYZ",
        "project_id": "663a233d783646caf92a467f8",
        "assignee": "example-user",
        "form": {},
        "created": "2024-05-07T13:13:15.860252+00:00",
        "due": "2024-05-08T13:13:15.860257+00:00",
    },
)
single_tasks_documentation.add_response(
    status.HTTP_404_NOT_FOUND, "Could not find task"
)


@states_router.get(
    "/tasks/{state_id}/{project_id}/{task_id}",
    openapi_extra=single_tasks_documentation.to_openapi(),
    tags=["States"],
)
async def get_task(state_id: str, project_id: str, task_id: str, response: Response):
    """
    Fetches a specific task.
    """
    inspect.getmembers(perseus.states, inspect.isclass)
    for item in inspect.getmembers(perseus.states, inspect.isclass):
        if (
            issubclass(item[1], perseus.states.BaseState)
            and not item[0] == perseus.states.BaseState.__name__
            and item[0] == state_id
        ):
            all_tasks = item[1].get_tasks(project_id=project_id)
            for task in all_tasks:
                if task.project_id == project_id and task.id == task_id:
                    return task.to_dict()

    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


assign_documentation = EndpointDocumentation(
    "/tasks/{state_id}/assign", "Assigns a specific task"
)
assign_documentation.request_body = EndpointDocumentationProperty(
    "body",
    EndpointDocumentationPropertyType.OBJECT,
    properties=[
        EndpointDocumentationProperty(
            "project_id", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty(
            "task_id", EndpointDocumentationPropertyType.STRING
        ),
    ],
)

assign_documentation.add_response(status.HTTP_200_OK, "Assigned task successfully")
assign_documentation.add_response(
    status.HTTP_404_NOT_FOUND, "Could not find state and / or project"
)
assign_documentation.add_response(
    status.HTTP_409_CONFLICT, "Cannot assign this task to the user"
)


@states_router.post(
    "/tasks/{state_id}/assign",
    openapi_extra=assign_documentation.to_openapi(),
    tags=["States"],
)
async def assign_task(
    state_id: str,
    project_id: Annotated[str, Body()],
    task_id: Annotated[str, Body()],
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Assigns a specific task to the currently logged-in user.
    """
    token_username = get_token_username(session)
    if token_username is not None:
        inspect.getmembers(perseus.states, inspect.isclass)
        for item in inspect.getmembers(perseus.states, inspect.isclass):
            if (
                issubclass(item[1], perseus.states.BaseState)
                and not item[0] == perseus.states.BaseState.__name__
                and item[0] == state_id
            ):
                db_manager = DatabaseManager()
                project = db_manager.get_item(Project, oid=project_id)
                if project is None:
                    response.status_code = status.HTTP_404_NOT_FOUND
                    return {}
                if not item[1].assign_task(project, task_id, token_username):
                    response.status_code = status.HTTP_409_CONFLICT
                return {}
        response.status_code = status.HTTP_404_NOT_FOUND
        return {}
    response.status_code = status.HTTP_418_IM_A_TEAPOT  # pragma: no cover
    return {}


unassign_documentation = EndpointDocumentation(
    "/tasks/{state_id}/{project_id}/{task_id}", "Unassigns a specific task"
)

unassign_documentation.add_response(status.HTTP_200_OK, "Unassigned task successfully")
unassign_documentation.add_response(
    status.HTTP_404_NOT_FOUND, "Could not find state and / or project"
)
unassign_documentation.add_response(
    status.HTTP_409_CONFLICT,
    "Cannot unassign this task from the user - user is maybe not the assignee or has the Owner role",
)


@states_router.delete(
    "/tasks/{state_id}/assign",
    openapi_extra=unassign_documentation.to_openapi(),
    tags=["States"],
)
async def unassign_task(
    state_id: str,
    project_id: Annotated[str, Body()],
    task_id: Annotated[str, Body()],
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Unassigns a specific task from the currently logged-in user or an OWNER.
    """
    token_username = get_token_username(session)

    if token_username is not None:
        inspect.getmembers(perseus.states, inspect.isclass)

        for item in inspect.getmembers(perseus.states, inspect.isclass):
            if (
                issubclass(item[1], perseus.states.BaseState)
                and not item[0] == perseus.states.BaseState.__name__
                and item[0] == state_id
            ):
                db_manager = DatabaseManager()
                project = db_manager.get_item(Project, oid=project_id)

                if project is None:
                    response.status_code = status.HTTP_404_NOT_FOUND
                    return {}

                assignee = item[1].task_assignee(project, task_id)

                is_owner = False

                if assignee != token_username:
                    user_roles = get_user_roles(token_username)
                    is_owner = CoreRoleName.OWNER.value in user_roles

                can_unassign = assignee == token_username or is_owner

                if not can_unassign:
                    response.status_code = status.HTTP_409_CONFLICT
                    return {}

                if not item[1].unassign_task(project, task_id):
                    response.status_code = status.HTTP_409_CONFLICT

                return {}

        response.status_code = status.HTTP_404_NOT_FOUND
        return {}

    response.status_code = status.HTTP_418_IM_A_TEAPOT  # pragma: no cover
    return {}


action_documentation = EndpointDocumentation(
    "/action/{state_id}/{project_id}/{task_id}", "Trigger a state action"
)
action_documentation.request_body = EndpointDocumentationProperty(
    "body", EndpointDocumentationPropertyType.OBJECT
)

action_documentation.add_response(
    status.HTTP_200_OK, "Action was executed successfully"
)
action_documentation.add_response(
    status.HTTP_404_NOT_FOUND, "Could not find state and / or project"
)
action_documentation.add_response(
    status.HTTP_409_CONFLICT, "The given project is not in this state"
)


@states_router.post(
    "/action/{state_id}/{project_id}/{task_id}",
    openapi_extra=action_documentation.to_openapi(),
    tags=["States"],
)
async def action(
    state_id: str,
    project_id: str,
    task_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Executes a certain action of a specific state on a project with any arbitrary content.
    """
    # pylint: disable=R0913,R0917
    token_username = get_token_username(session)
    if token_username is not None:
        content = await request.json()
        inspect.getmembers(perseus.states, inspect.isclass)
        for item in inspect.getmembers(perseus.states, inspect.isclass):
            if (
                issubclass(item[1], perseus.states.BaseState)
                and not item[0] == perseus.states.BaseState.__name__
                and item[0] == state_id
            ):
                db_manager = DatabaseManager()
                project = db_manager.get_item(Project, oid=project_id)
                if project is None:
                    response.status_code = status.HTTP_404_NOT_FOUND
                    return {}
                if item[0] not in project.state_machine.current_states():
                    response.status_code = status.HTTP_409_CONFLICT
                    return {}
                assignee = item[1].task_assignee(project, task_id)
                if assignee != token_username:
                    response.status_code = status.HTTP_409_CONFLICT
                else:
                    item[1].handle_action(project, task_id, content)
                    return {}
        response.status_code = status.HTTP_404_NOT_FOUND
        return {}
    response.status_code = status.HTTP_418_IM_A_TEAPOT  # pragma: no cover
    return {}
