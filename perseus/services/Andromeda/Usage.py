from fastapi import HTTPException

from typing import Any

from perseus.datamanager import DatabaseManager, Person, Project, ResourceUsage

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ..BaseService import BaseService
from ..Usage import Usage as BaseUsage
from ...security import get_user_from_headers


class Usage(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/Usage"

    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_usage_doc = EndpointDocumentation(
            "{project_oid}", "Get resource usage for a compute project"
        )
        get_usage_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The object id of the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_usage_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                description="The compute project id",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_usage_doc.add_response(
            200,
            "Resource usage was retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "used",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourceUsage.openapi_documentation_property(),
                ),
            ],
            {"used": []},
        )
        get_usage_doc.add_response(
            400,
            "Missing required parameter",
            error_response,
            {"detail": "Missing compute_project_id parameter"},
        )
        get_usage_doc.add_response(
            403,
            "Username missing",
            error_response,
            {"detail": "Username missing"},
        )
        get_usage_doc.add_response(
            404,
            "User or project not found",
            error_response,
            {"detail": "Project not found"},
        )

        get_contingents_doc = EndpointDocumentation(
            "used-contingents", "Get used contingents for a compute project"
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The object id of the project",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                description="The compute project id",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_contingents_doc.add_response(
            200,
            "Used contingents were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "used",
                    EndpointDocumentationPropertyType.ARRAY,
                ),
            ],
            {"used": []},
        )
        get_contingents_doc.add_response(
            400,
            "Missing required parameter",
            error_response,
            {"detail": "Missing project_oid parameter"},
        )
        get_contingents_doc.add_response(
            403,
            "Username missing",
            error_response,
            {"detail": "Username missing"},
        )
        get_contingents_doc.add_response(
            404,
            "User or project not found",
            error_response,
            {"detail": "Project not found"},
        )

        Usage.add_get_documentation(get_usage_doc)
        Usage.add_get_documentation(get_contingents_doc)

    @classmethod
    def handle_get(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        project_oid: str | None = None,
        compute_project_id: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        if compute_project_id is None:
            raise HTTPException(
                status_code=400, detail="Missing compute_project_id parameter"
            )

        if path == "used-contingents" and project_oid is None:
            raise HTTPException(status_code=400, detail="Missing project_oid parameter")

        if project_oid is None:
            project_oid = path

        # check whether the user is allowed to view the project
        project = db_manager.get_item(
            Project,
            oid=project_oid,
            search_filter={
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
            },
        )
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        if path == "used-contingents":
            return BaseUsage.handle_get(
                path,
                project_oid=project_oid,
                compute_project_id=compute_project_id,
                **kwargs,
            )

        usages = (
            db_manager.get_items(
                ResourceUsage,
                search_filter={
                    "project_oid": str(project.db_id),
                    "compute_project_id": compute_project_id,
                },
            )
            or []
        )

        if str(user.db_id) != project.principal_investigator_id:
            for usage in usages:
                usage.user = None

        return {"used": [usage.json_repr() for usage in usages]}
