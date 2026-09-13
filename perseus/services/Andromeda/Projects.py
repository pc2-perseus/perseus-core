from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Person, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ...security import get_user_from_headers
from ..BaseService import BaseService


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
            [Project.openapi_documentation_property()],
            {
                "_id": "6735c0d3594ba1e5b022def0",
                "abbreviation": "hpc-prf-abc",
                "title": "Example Project",
                "source": {
                    "name": "JARDS",
                    "foreign_id": "ABC-123",
                    "raw": {},
                },
                "state_machine": {
                    "events": [],
                },
                "data_deletion_periods": [],
            },
        )
        get_project_doc.add_response(
            403, "Forbidden", error_response, {"detail": "Forbidden"}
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
        get_responsible_users_doc.add_response(
            200,
            "Responsible users were retrieved successfully",
            [
                Person.openapi_documentation_property(
                    accept_null=True, property_name="principal_investigator"
                ),
                Person.openapi_documentation_property(
                    accept_null=True, property_name="person_of_contact"
                ),
            ],
            {
                "principal_investigator": {
                    "_id": "6735c0d3594ba1e5b022def0",
                    "username": "mamu",
                    "firstname": "Max",
                    "lastname": "Mustermann",
                    "email": "max.mustermann@example.com",
                },
                "person_of_contact": None,
            },
        )
        get_responsible_users_doc.add_response(
            403, "Forbidden", error_response, {"detail": "Forbidden"}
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

            return {
                "principal_investigator": pi.json_repr() if pi is not None else None,
                "person_of_contact": pc.json_repr() if pc is not None else None,
            }

        project = db_manager.get_item(Project, oid=path, search_filter=is_member_filter)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        response = project.json_repr()
        response["source"]["raw"] = {}
        response["state_machine"]["events"] = []
        response["data_deletion_periods"] = []

        return response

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
