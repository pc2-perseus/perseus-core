from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Job, Person, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ...security import get_user_from_headers
from ..BaseService import BaseService
from ..JobManager import JobManager


class Jobs(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/jobs"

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
                ),
                EndpointDocumentationProperty(
                    "count",
                    EndpointDocumentationPropertyType.NUMBER,
                ),
            ],
            {"jobs": [], "count": 0},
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

        get_group_doc = EndpointDocumentation(
            "{project_oid}/{compute_project_id}/group/{group_id}",
            "Get all jobs of a group job, ordered by ascending group index",
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="project_oid",
                description="The object id of the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="compute_project_id",
                description="The id of the compute project within the project",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="group_id",
                description="Group id shared by all jobs of the group job",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=True,
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page",
                description="Page number, starting at 1",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page_size",
                description="Page size, max 100",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
            )
        )
        get_group_doc.add_response(
            200,
            "Group jobs were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "jobs",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Job.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "count",
                    EndpointDocumentationPropertyType.NUMBER,
                ),
            ],
            {"jobs": [], "count": 0},
        )
        get_group_doc.add_response(
            400,
            "Invalid pagination parameters",
            error_response,
            {"detail": "Invalid pagination parameters"},
        )
        get_group_doc.add_response(
            403,
            "Username missing",
            error_response,
            {"detail": "Username missing"},
        )
        get_group_doc.add_response(
            404,
            "Resource or job group not found",
            error_response,
            {"detail": "Job group not found"},
        )

        Jobs.add_get_documentation(get_doc)
        Jobs.add_get_documentation(get_group_doc)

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
        project_oid, compute_project_id, group_id = JobManager.parse_job_group_path(
            path
        )
        user = get_user_from_headers(headers, throw=True)

        db_manager = DatabaseManager()

        project = cls._get_project_for_user(db_manager, project_oid, user)
        cls._validate_compute_project(project, compute_project_id)

        search_filter, sort_by = JobManager.build_job_search_filter(
            str(project.db_id), compute_project_id, group_id
        )
        if not cls._can_view_project_jobs(project, user):
            search_filter["user"] = user.username

        parsed_page, parsed_page_size = cls.parse_page(page, page_size)
        jobs = db_manager.get_items(
            Job,
            search_filter=search_filter,
            sort_by=sort_by,
            page=parsed_page,
            size=parsed_page_size,
        )
        if jobs is None:
            jobs = []

        if group_id is not None and not jobs:
            group_exists = (
                db_manager.get_item(Job, search_filter=search_filter) is not None
            )
            if not group_exists:
                raise HTTPException(status_code=404, detail="Job group not found")

        return {
            "jobs": [job.json_repr() for job in jobs],
            "count": db_manager.count_items(Job, search_filter=search_filter),
        }
