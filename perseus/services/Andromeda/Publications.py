from typing import Any, get_args

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    Project,
    Publication,
    PublicationType,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ...security import get_user_from_headers
from ..BaseService import BaseService
from ..Publications import Publications as PublicationsService


class Publications(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/publications"

    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_doc = EndpointDocumentation(
            "",
            "Get all publications of a project the current user is responsible for",
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The object id of the project",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_doc.add_response(
            200,
            "Publications were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "publications",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Publication.openapi_documentation_property(),
                ),
            ],
            {"publications": []},
        )
        get_doc.add_response(
            400,
            "Bad request",
            error_response,
            {"detail": "Missing parameter 'project_oid'"},
        )
        get_doc.add_response(403, "Forbidden", error_response, {"detail": "Forbidden"})
        get_doc.add_response(
            404, "Project not found", error_response, {"detail": "Project not found"}
        )

        post_doc = EndpointDocumentation(
            "",
            "Add a publication to a project the current user is responsible for",
        )
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "ptype",
                    EndpointDocumentationPropertyType.STRING,
                    enum=list(get_args(PublicationType)),
                ),
                EndpointDocumentationProperty(
                    "content",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "abstract",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Publication was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_doc.add_response(
            400,
            "Bad request",
            error_response,
            {"detail": "Missing parameter 'project_oid'"},
        )
        post_doc.add_response(403, "Forbidden", error_response, {"detail": "Forbidden"})
        post_doc.add_response(
            404, "Project not found", error_response, {"detail": "Project not found"}
        )

        Publications.add_get_documentation(
            get_doc,
            "Fetch all publications of a project. Only the principal investigator "
            "and person of contact of the project are allowed to use this endpoint.",
        )
        Publications.add_post_documentation(
            post_doc,
            "Add a new publication to a project. Only the principal investigator and "
            "person of contact of the project are allowed to use this endpoint. See "
            "the Publications service for details on the request body.",
        )

    @classmethod
    def _responsible_project(
        cls, project_oid: str | None, headers: dict[str, str] | None
    ) -> Project:
        """Load the project and ensure the current user is its PI or PC.

        Raises an HTTPException if the user is unauthenticated (403), the
        project oid is missing (400), the project does not exist (404) or the
        user is neither the principal investigator nor the person of contact
        of the project (403).
        """
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        if project_oid is None:
            raise HTTPException(
                status_code=400, detail="Missing parameter 'project_oid'"
            )

        project = DatabaseManager().get_item(Project, oid=project_oid)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        if str(user.db_id) not in (
            project.principal_investigator_id,
            project.person_of_contact_id,
        ):
            raise HTTPException(status_code=403, detail="Forbidden")

        return project

    @classmethod
    def handle_get(
        cls,
        path: str,
        project_oid: str | None = None,
        headers: dict[str, str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        project = cls._responsible_project(project_oid, headers)
        return {
            "publications": [
                publication.json_repr() for publication in project.publications
            ]
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_oid: str | None = None,
        headers: dict[str, str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        cls._responsible_project(project_oid, headers)
        return PublicationsService.handle_post(
            "add", project_oid=project_oid, headers=headers, **kwargs
        )
