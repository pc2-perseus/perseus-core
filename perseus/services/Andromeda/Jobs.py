from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Job, Person, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ..BaseService import BaseService
from ...security import get_user_from_headers


class Jobs(BaseService):
    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_doc = EndpointDocumentation(
            "{project_oid}/{compute_project_id}",
            "Get jobs of a compute project",
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="project_oid",
                description="The object id of the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="compute_project_id",
                description="The id of the compute project within the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page",
                description="Page number, starting at 1",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page_size",
                description="Page size, max 100",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
            )
        )
        get_doc.add_response(
            200,
            "Jobs were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "jobs",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Job.openapi_documentation_property(),
                )
            ],
            {"jobs": []},
        )
        get_doc.add_response(
            400,
            "Invalid pagination parameters",
            error_response,
            {"detail": "Invalid pagination parameters"},
        )
        get_doc.add_response(
            403,
            "Username missing",
            error_response,
            {"detail": "Username missing"},
        )
        get_doc.add_response(
            404,
            "Resource not found",
            error_response,
            {"detail": "Project not found"},
        )

        Jobs.add_get_documentation(get_doc)

    @classmethod
    def _get_project_for_user(
        cls, db_manager: DatabaseManager, project_oid: str, user: Person
    ) -> Project:
        project = db_manager.get_item(
            Project,
            oid=project_oid,
            search_filter={
                "$or": [
                    {"principal_investigator_id": str(user.db_id)},
                    {"person_of_contact_id": str(user.db_id)},
                    {"member_ids": {"$in": [str(user.db_id)]}},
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
        return project

    @classmethod
    def _validate_compute_project(cls, project: Project, compute_project_id: str):
        if not any(
            compute_project.compute_project_id == compute_project_id
            for compute_project in project.compute_projects
        ):
            raise HTTPException(status_code=404, detail="Compute project not found")

    @classmethod
    def _can_view_project_jobs(cls, project: Project, user: Person) -> bool:
        user_oid = str(user.db_id)
        return user_oid in {
            project.principal_investigator_id,
            project.person_of_contact_id,
        }

    @classmethod
    def handle_get(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        page: str | int | None = None,
        page_size: str | int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        path_parts = path.split("/")
        if len(path_parts) != 2:
            raise HTTPException(status_code=404, detail="Not found")

        project_oid, compute_project_id = path_parts
        user = get_user_from_headers(headers, throw=True)

        db_manager = DatabaseManager()

        project = cls._get_project_for_user(db_manager, project_oid, user)
        cls._validate_compute_project(project, compute_project_id)

        search_filter = {
            "project_oid": str(project.db_id),
            "compute_project_id": compute_project_id,
        }
        if not cls._can_view_project_jobs(project, user):
            search_filter["user"] = user.username

        parsed_page, parsed_page_size = cls.parse_page(page, page_size)
        jobs = db_manager.get_items(
            Job,
            search_filter=search_filter,
            sort_by={"submitted": -1, "job_id": 1},
            page=parsed_page,
            size=parsed_page_size,
        )
        if jobs is None:
            jobs = []

        return {"jobs": [job.json_repr() for job in jobs]}
