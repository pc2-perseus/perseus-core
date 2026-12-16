from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Person, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from perseus.model.andromeda.project.details import (
    ProjectComputeProjectResponse,
    ProjectDetailResponse,
    ProjectSourceResponse,
    ProjectStateMachineResponse,
)
from perseus.model.andromeda.project.responsible_users import (
    ResponsibleUserResponse,
    ResponsibleUsersResponse,
)

from ...security import get_user_from_headers
from ..BaseService import BaseService


def _responsible_user_response(
    person: Person | None,
) -> ResponsibleUserResponse | None:
    if person is None:
        return None

    return ResponsibleUserResponse(
        **{
            "_id": str(person.db_id),
            "username": person.username,
            "title": person.title,
            "firstname": person.firstname,
            "lastname": person.lastname,
            "email": person.email,
        }
    )


class Projects(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/projects"

    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_overview_doc = EndpointDocumentation(
            "overview", "Get an overview of projects for the current user"
        )
        get_overview_doc.add_response(
            200,
            "Project overview was retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "items",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "abbreviation",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "title",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "foreign_id",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "source_name",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "project_type",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "start",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "end",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "is_active",
                                EndpointDocumentationPropertyType.BOOLEAN,
                            ),
                            EndpointDocumentationProperty(
                                "is_followup",
                                EndpointDocumentationPropertyType.BOOLEAN,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "predecessor_id",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "current_states",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items", EndpointDocumentationPropertyType.STRING
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            {
                "items": [
                    {
                        "_id": "6735c0d3594ba1e5b022def0",
                        "abbreviation": "hpc-prf-abc",
                        "title": "Example Project",
                        "foreign_id": "ABC-123",
                        "source_name": "JARDS",
                        "project_type": "normal",
                        "start": "2026-01-01T00:00:00+00:00",
                        "end": "2026-12-31T23:59:59+00:00",
                        "is_active": True,
                        "is_followup": False,
                        "predecessor_id": None,
                        "current_states": ["InitialState"],
                    }
                ]
            },
        )
        get_overview_doc.add_response(
            403, "Forbidden", error_response, {"detail": "Forbidden"}
        )
        get_overview_doc.add_response(
            404, "User not found", error_response, {"detail": "User not found"}
        )

        get_project_doc = EndpointDocumentation(
            "{project_oid}", "Get a project for the current user"
        )
        get_project_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The object id of the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )

        get_project_doc.add_response(
            200,
            "Project was retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "_id", EndpointDocumentationPropertyType.STRING
                ),
                *[
                    EndpointDocumentationProperty(
                        name,
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    )
                    for name in (
                        "abbreviation",
                        "title",
                        "description",
                        "project_type",
                        "affiliation_id",
                        "principal_investigator_id",
                        "person_of_contact_id",
                        "start",
                        "end",
                    )
                ],
                EndpointDocumentationProperty(
                    "source",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                    properties=[
                        EndpointDocumentationProperty(
                            "name",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "foreign_id",
                            EndpointDocumentationPropertyType.STRING,
                            EndpointDocumentationPropertyType.NUMBER,
                        ),
                        EndpointDocumentationProperty(
                            "is_followup",
                            EndpointDocumentationPropertyType.BOOLEAN,
                        ),
                        EndpointDocumentationProperty(
                            "predecessor_id",
                            EndpointDocumentationPropertyType.STRING,
                            EndpointDocumentationPropertyType.NULL,
                        ),
                    ],
                ),
                *[
                    EndpointDocumentationProperty(
                        name,
                        EndpointDocumentationPropertyType.ARRAY,
                        items=EndpointDocumentationProperty(
                            "items",
                            EndpointDocumentationPropertyType.OBJECT,
                        ),
                    )
                    for name in (
                        "scientific_fields",
                        "granted_resources",
                        "granted_limits",
                        "publications",
                    )
                ],
                EndpointDocumentationProperty(
                    "is_active",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
                EndpointDocumentationProperty(
                    "compute_projects",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "compute_project_id",
                                EndpointDocumentationPropertyType.STRING,
                            )
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "state_machine",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[
                        EndpointDocumentationProperty(
                            "current_states",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                        )
                    ],
                ),
            ],
            {
                "_id": "6735c0d3594ba1e5b022def0",
                "abbreviation": "hpc-prf-abc",
                "title": "Example Project",
                "description": None,
                "project_type": "normal",
                "source": {
                    "name": "JARDS",
                    "foreign_id": "ABC-123",
                    "is_followup": False,
                    "predecessor_id": None,
                },
                "affiliation_id": None,
                "principal_investigator_id": None,
                "person_of_contact_id": None,
                "scientific_fields": [],
                "start": None,
                "end": None,
                "is_active": True,
                "granted_resources": [],
                "granted_limits": [],
                "compute_projects": [],
                "publications": [],
                "state_machine": {
                    "current_states": [],
                },
            },
        )
        get_project_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )

        get_project_doc.add_response(
            404,
            "User or project not found",
            error_response,
            {"detail": "Project not found"},
        )

        get_responsible_users_doc = EndpointDocumentation(
            "responsible-users/{project_oid}",
            "Get the principal investigator and person of contact for a project",
        )
        get_responsible_users_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The object id of the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )

        responsible_user_properties = [
            EndpointDocumentationProperty(
                "_id",
                EndpointDocumentationPropertyType.STRING,
            ),
            EndpointDocumentationProperty(
                "username",
                EndpointDocumentationPropertyType.STRING,
                EndpointDocumentationPropertyType.NULL,
            ),
            EndpointDocumentationProperty(
                "title",
                EndpointDocumentationPropertyType.STRING,
                EndpointDocumentationPropertyType.NULL,
            ),
            EndpointDocumentationProperty(
                "firstname",
                EndpointDocumentationPropertyType.STRING,
            ),
            EndpointDocumentationProperty(
                "lastname",
                EndpointDocumentationPropertyType.STRING,
            ),
            EndpointDocumentationProperty(
                "email",
                EndpointDocumentationPropertyType.STRING,
            ),
        ]

        get_responsible_users_doc.add_response(
            200,
            "Responsible users were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "principal_investigator",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                    properties=responsible_user_properties,
                ),
                EndpointDocumentationProperty(
                    "person_of_contact",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                    properties=responsible_user_properties,
                ),
            ],
            {
                "principal_investigator": {
                    "_id": "6735c0d3594ba1e5b022def0",
                    "username": "max.mustermann",
                    "title": None,
                    "firstname": "Max",
                    "lastname": "Mustermann",
                    "email": "max.mustermann@example.com",
                },
                "person_of_contact": None,
            },
        )
        get_responsible_users_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )

        get_responsible_users_doc.add_response(
            404,
            "User or project not found",
            error_response,
            {"detail": "Project not found"},
        )

        post_doc = EndpointDocumentation(
            "{path}", "Validate access to project service for the current user"
        )
        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "path",
                description="Path value for the project service request",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        post_doc.add_response(
            200,
            "Project service request was completed successfully",
            [],
            {},
        )
        post_doc.add_response(403, "Forbidden", error_response, {"detail": "Forbidden"})
        post_doc.add_response(
            404, "User not found", error_response, {"detail": "User not found"}
        )

        Projects.add_get_documentation(get_overview_doc)
        Projects.add_get_documentation(get_project_doc)
        Projects.add_get_documentation(get_responsible_users_doc)
        Projects.add_post_documentation(post_doc)

    @classmethod
    def handle_get(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        is_member_filter = {
            "$or": [
                {"principal_investigator_id": str(user.db_id)},
                {"person_of_contact_id": str(user.db_id)},
                {
                    "member_ids": {"$in": [str(user.db_id)]},
                },
                {
                    "compute_projects": {
                        "$elemMatch": {"member_ids": {"$in": [str(user.db_id)]}}
                    }
                },
            ]
        }

        if path == "overview":
            projects = db_manager.get_items(
                Project,
                search_filter=is_member_filter,
            )

            if projects is None:
                return {"items": []}

            items = [
                {
                    "_id": str(project.db_id),
                    "abbreviation": project.abbreviation,
                    "title": project.title,
                    "foreign_id": (
                        project.source.foreign_id
                        if project.source is not None
                        else None
                    ),
                    "source_name": project.source.name
                    if project.source is not None
                    else None,
                    "project_type": project.project_type,
                    "start": project.start,
                    "end": project.end,
                    "is_active": project.is_active,
                    "is_followup": (
                        project.source.is_followup
                        if project.source is not None
                        else None
                    ),
                    "predecessor_id": (
                        project.source.predecessor_id
                        if project.source is not None
                        else None
                    ),
                    "current_states": project.state_machine.current_states(),
                }
                for project in projects
                if "Andromeda" not in project.state_machine.current_states()
            ]

            return {"items": items}

        if path.startswith("responsible-users/"):
            project_oid = path.split("/", 1)[1] or None

            if project_oid is None:
                raise HTTPException(status_code=404, detail="No project oid provided")

            project = db_manager.get_item(
                Project, oid=project_oid, search_filter=is_member_filter
            )
            if project is None:
                raise HTTPException(status_code=404, detail="Project not found")

            pi = (
                db_manager.get_item(Person, oid=project.principal_investigator_id)
                if project.principal_investigator_id is not None
                else None
            )
            pc = (
                db_manager.get_item(Person, oid=project.person_of_contact_id)
                if project.person_of_contact_id is not None
                else None
            )

            response = ResponsibleUsersResponse(
                principal_investigator=_responsible_user_response(pi),
                person_of_contact=_responsible_user_response(pc),
            )

            return response.model_dump(by_alias=True)

        project = db_manager.get_item(Project, oid=path, search_filter=is_member_filter)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        source = (
            ProjectSourceResponse(
                name=project.source.name,
                foreign_id=project.source.foreign_id,
                is_followup=project.source.is_followup,
                predecessor_id=project.source.predecessor_id,
            )
            if project.source is not None
            else None
        )

        response = ProjectDetailResponse(
            **{
                "_id": str(project.db_id),
                "abbreviation": project.abbreviation,
                "title": project.title,
                "description": project.description,
                "project_type": project.project_type,
                "source": source,
                "affiliation_id": project.affiliation_id,
                "principal_investigator_id": project.principal_investigator_id,
                "person_of_contact_id": project.person_of_contact_id,
                "scientific_fields": [
                    field.json_repr() for field in project.scientific_fields
                ],
                "start": project.start,
                "end": project.end,
                "is_active": project.is_active,
                "granted_resources": [
                    resource.json_repr() for resource in project.granted_resources
                ],
                "granted_limits": [
                    limit.json_repr() for limit in project.granted_limits
                ],
                "compute_projects": [
                    ProjectComputeProjectResponse(
                        compute_project_id=compute_project.compute_project_id,
                    )
                    for compute_project in project.compute_projects
                ],
                "publications": [
                    publication.json_repr() for publication in project.publications
                ],
                "state_machine": ProjectStateMachineResponse(
                    current_states=project.state_machine.current_states(),
                ),
            }
        )

        return response.model_dump(by_alias=True)

    @classmethod
    def handle_post(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        affiliation_oid: str | None = None,
        nationalities: list[str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        return {}
