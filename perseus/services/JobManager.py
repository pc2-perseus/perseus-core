from typing import Any

from fastapi import HTTPException

from perseus.datamanager import Cluster, DatabaseManager, Job, Person, Project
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
        JobManager.add_permission(CoreRoleName.SUPPORT_L1)
        JobManager.add_permission(CoreRoleName.SUPPORT_L2)
        JobManager.add_permission(CoreRoleName.SUPPORT_L3)
        JobManager.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)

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

        get_user_doc = EndpointDocumentation(
            "user/{person_oid}",
            "Fetch jobs for a specific person, across all their projects",
        )
        get_user_doc.add_parameter(
            EndpointDocumentationParameter(
                name="person_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Person ObjectId",
            )
        )
        get_user_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page number, starting at 1",
            )
        )
        get_user_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page_size",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page size, max 100",
            )
        )
        get_user_doc.add_response(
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
        get_user_doc.add_response(
            400,
            "Invalid pagination parameters",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid pagination parameters"},
        )
        get_user_doc.add_response(
            404,
            "Person not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Person not found"},
        )

        get_group_doc = EndpointDocumentation(
            "{project_oid}/{compute_project_id}/group/{group_id}",
            "Fetch all jobs of a group job, ordered by ascending group index",
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Project id",
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="compute_project_id",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Compute project id",
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="group_id",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=True,
                description="Group id shared by all jobs of the group job",
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page number, starting at 1",
            )
        )
        get_group_doc.add_parameter(
            EndpointDocumentationParameter(
                name="page_size",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=False,
                description="Page size, max 100",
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
                )
            ],
            {"jobs": []},
        )
        get_group_doc.add_response(
            400,
            "Invalid pagination parameters",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid pagination parameters"},
        )
        get_group_doc.add_response(
            404,
            "Endpoint, project, compute project, or job group not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Job group not found"},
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
        JobManager.add_get_documentation(get_user_doc)
        JobManager.add_get_documentation(get_group_doc)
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
    def parse_job_group_path(cls, path: str) -> tuple[str, str, int | None]:
        """
        Parses a jobs path into project_oid, compute_project_id, and an
        optional group_id. Accepts either "{project_oid}/{compute_project_id}"
        or "{project_oid}/{compute_project_id}/group/{group_id}".

        :param path: The sub path of the request
        :type path: str
        :return: The project oid, compute project id, and group id (None if
            the path does not refer to a job group)
        :rtype: tuple[str, str, int | None]
        """
        path_parts = path.split("/")
        if len(path_parts) == 2:
            project_oid, compute_project_id = path_parts
            return project_oid, compute_project_id, None
        if len(path_parts) == 4 and path_parts[2] == "group":
            project_oid, compute_project_id, _, group_id_str = path_parts
            try:
                group_id = int(group_id_str)
            except ValueError as exception:
                raise HTTPException(
                    status_code=404, detail="Job group ID must be a number"
                ) from exception
            return project_oid, compute_project_id, group_id
        raise HTTPException(status_code=404, detail="Endpoint not found")

    @classmethod
    def build_job_search_filter(
        cls, project_oid: str, compute_project_id: str, group_id: int | None
    ) -> tuple[dict[str, Any], dict[str, int]]:
        """
        Builds the job search filter and sort order for a jobs query.

        Jobs that are not part of a group (or are the first job of a group)
        are matched when group_id is None; otherwise all jobs of the given
        group are matched, sorted by ascending group index.

        :param project_oid: The project oid
        :type project_oid: str
        :param compute_project_id: The compute project id
        :type compute_project_id: str
        :param group_id: The job group id, or None to fetch ungrouped jobs
        :type group_id: int | None
        :return: The search filter and sort order
        :rtype: tuple[dict[str, Any], dict[str, int]]
        """
        if group_id is None:
            search_filter = {
                "project_oid": project_oid,
                "compute_project_id": compute_project_id,
                "$or": [
                    {"group_id": {"$exists": False}},
                    {"group_id": None},
                    {"group_index": 0},
                ],
            }
            sort_by = {"submitted": -1, "job_id": 1}
        else:
            search_filter = {
                "project_oid": project_oid,
                "compute_project_id": compute_project_id,
                "group_id": group_id,
            }
            sort_by = {"group_index": 1}
        return search_filter, sort_by

    @classmethod
    def handle_get(
        cls,
        path: str,
        page: str | int | None = None,
        page_size: str | int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()

        parsed_page, parsed_page_size = cls.parse_page(page, page_size)

        path_parts = path.split("/")
        if path_parts[0] == "user":
            if len(path_parts) != 2 or not path_parts[1]:
                raise HTTPException(status_code=404, detail="Endpoint not found")

            person_oid = path_parts[1]

            person = db_manager.get_item(Person, oid=person_oid)
            if person is None:
                raise HTTPException(status_code=404, detail="Person not found")

            jobs = db_manager.get_items(
                Job,
                search_filter={"user": person.username},
                sort_by={"submitted": -1, "job_id": 1},
                page=parsed_page,
                size=parsed_page_size,
            )
            return {"jobs": [job.json_repr() for job in (jobs or [])]}

        project_oid, compute_project_id, group_id = cls.parse_job_group_path(path)

        project = db_manager.get_item(Project, oid=project_oid)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        cls._validate_compute_project(project, compute_project_id)

        search_filter, sort_by = cls.build_job_search_filter(
            project_oid, compute_project_id, group_id
        )

        jobs = db_manager.get_items(
            Job,
            search_filter=search_filter,
            sort_by=sort_by,
            page=parsed_page,
            size=parsed_page_size,
        )

        if group_id is not None and not jobs:
            group_exists = (
                db_manager.get_item(Job, search_filter=search_filter) is not None
            )
            if not group_exists:
                raise HTTPException(status_code=404, detail="Job group not found")

        return {"jobs": [job.json_repr() for job in (jobs or [])]}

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
