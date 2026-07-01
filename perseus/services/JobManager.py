from typing import Any

from fastapi import HTTPException

from perseus.datamanager import Cluster, DatabaseManager, Job, Project
from perseus.datamanager.kwargs_by_dataclass import kwargs_by_dataclass
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService


class JobManager(BaseService):
    MAX_PAGE_SIZE = 100

    @classmethod
    def initialize(cls):
        JobManager.add_permission(CoreRoleName.OWNER)
        JobManager.add_permission(CoreRoleName.CLUSTER_ADMIN)

        get_doc = EndpointDocumentation(
            "{project_oid}/{compute_project_id}",
            "Fetch jobs for a compute project",
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Project ObjectId",
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="compute_project_id",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Compute project id",
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page number, starting at 1",
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page_size",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page size, max 100",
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
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid pagination parameters"},
        )
        get_doc.add_response(
            404,
            "Endpoint, project, or compute project not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Project not found"},
        )

        post_doc = EndpointDocumentation(
            "add",
            "Add or update jobs",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "jobs",
                        EndpointDocumentationPropertyType.ARRAY,
                        items=Job.openapi_documentation_property(),
                    )
                ],
            ),
        )
        post_doc.add_response(
            200,
            "Jobs were added or updated successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        post_doc.add_response(
            400,
            "Missing or invalid job list, or invalid job data",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Missing or invalid job list"},
        )
        post_doc.add_response(
            404,
            "Endpoint, project, compute project, or cluster not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Project not found"},
        )

        JobManager.add_get_documentation(get_doc)
        JobManager.add_post_documentation(post_doc)

    @classmethod
    def _validate_compute_project(cls, project: Project, compute_project_id: str):
        """
        Validates if a compute project exists within a given project based on the compute project ID.
        """
        if not any(
            compute_project.compute_project_id == compute_project_id
            for compute_project in project.compute_projects
        ):
            raise HTTPException(status_code=404, detail="Compute project not found")

    @classmethod
    def _validate_cluster(cls, db_manager: DatabaseManager, cluster_id: str):
        """
        Validates the existence of a cluster with the specified cluster ID.
        """
        cluster = db_manager.get_item(Cluster, search_filter={"id": cluster_id})
        if cluster is None:
            raise HTTPException(status_code=404, detail="Cluster not found")

    @classmethod
    def handle_get(
        cls,
        path: str,
        page: str | int | None = None,
        page_size: str | int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        path_parts = path.split("/")

        if len(path_parts) == 2:
            project_oid, compute_project_id = path_parts
            parsed_page, parsed_page_size = cls.parse_page(page, page_size)

            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                raise HTTPException(status_code=404, detail="Project not found")

            cls._validate_compute_project(project, compute_project_id)

            jobs = db_manager.get_items(
                Job,
                search_filter={
                    "project_oid": project_oid,
                    "compute_project_id": compute_project_id,
                },
                sort_by={"submitted": -1, "job_id": 1},
                page=parsed_page,
                size=parsed_page_size,
            )
            if jobs is None:
                jobs = []

            return {"jobs": [job.json_repr() for job in jobs]}

        raise HTTPException(status_code=404, detail="Endpoint not found")

    @classmethod
    def handle_post(
        cls,
        path: str,
        jobs: list[dict[str, Any]] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "add":
            if jobs is None or not isinstance(jobs, list):
                raise HTTPException(
                    status_code=400, detail="Missing or invalid job list"
                )

            db_manager = DatabaseManager()
            try:
                parsed_jobs = [
                    Job.load(
                        **kwargs_by_dataclass(
                            Job,
                            **{
                                key: value for key, value in job.items() if key != "_id"
                            },
                        )
                    )
                    for job in jobs
                ]
            except (AttributeError, TypeError, ValueError) as exception:
                raise HTTPException(
                    status_code=400, detail="Invalid job data"
                ) from exception

            for job in parsed_jobs:
                project = db_manager.get_item(Project, oid=job.project_oid)
                if project is None:
                    raise HTTPException(status_code=404, detail="Project not found")

                cls._validate_compute_project(project, job.compute_project_id)
                cls._validate_cluster(db_manager, job.cluster_id)

            for job in parsed_jobs:
                existing_job = db_manager.get_item(
                    Job,
                    search_filter={"job_id": job.job_id, "cluster_id": job.cluster_id},
                )

                if job.group_id is not None and job.group_index is not None:
                    existing_group_job = db_manager.get_item(
                        Job,
                        search_filter={
                            "group_id": job.group_id,
                            "group_index": job.group_index,
                            "cluster_id": job.cluster_id,
                        },
                    )

                    if existing_group_job is not None:
                        job._id = existing_group_job._id
                elif existing_job is not None:
                    job._id = existing_job.db_id

                oid = db_manager.add_item(job)
                if oid is None:
                    return {"success": False}

            return {"success": True}

        raise HTTPException(status_code=404, detail="Endpoint not found")
