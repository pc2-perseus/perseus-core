from typing import Any

from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)
from perseus.datamanager import (
    DatabaseManager,
    Project,
    ResourceUsage,
    Resource,
    Job,
)

from .BaseService import BaseService


class Usage(BaseService):
    @classmethod
    def initialize(cls):
        Usage.add_permission(CoreRoleName.OWNER)
        Usage.add_permission(CoreRoleName.FORMAL_REVIEWER)
        Usage.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        Usage.add_permission(CoreRoleName.REVIEW_MANAGER)
        Usage.add_permission(CoreRoleName.SUPPORT_L1)
        Usage.add_permission(CoreRoleName.SUPPORT_L2)
        Usage.add_permission(CoreRoleName.SUPPORT_L3)
        Usage.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        Usage.add_permission(CoreRoleName.CLUSTER_ADMIN)

        get_doc = EndpointDocumentation(
            "{project_oid}", "Get usage data for a specific compute project"
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                "path",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the project",
                required=True,
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The compute project id within the project",
                required=True,
            )
        )
        get_doc.add_response(
            200,
            "Usage was retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "used",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=ResourceUsage.openapi_documentation_property(),
                ),
            ],
            {"used": []},
        )

        get_jobs_doc = EndpointDocumentation(
            "jobs", "Get jobs for a specific compute project"
        )
        get_jobs_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the project",
                required=True,
            )
        )
        get_jobs_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The compute project id within the project",
                required=True,
            )
        )
        get_jobs_doc.add_parameter(
            EndpointDocumentationParameter(
                "page",
                "query",
                EndpointDocumentationPropertyType.NUMBER,
                "Page number, starting at 1",
                required=False,
            )
        )
        get_jobs_doc.add_parameter(
            EndpointDocumentationParameter(
                "page_size",
                "query",
                EndpointDocumentationPropertyType.NUMBER,
                "Page size",
                required=False,
            )
        )
        get_jobs_doc.add_response(
            200,
            "Jobs were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "jobs",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Job.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "used",
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
            {"jobs": []},
        )

        get_contingents_doc = EndpointDocumentation(
            "used-contingents", "Get used contingents per resource for a compute project"
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the project",
                required=True,
            )
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The compute project id within the project",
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
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "resource_id",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "phases",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "start",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "end",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "value",
                                            EndpointDocumentationPropertyType.NUMBER,
                                        ),
                                        EndpointDocumentationProperty(
                                            "max",
                                            EndpointDocumentationPropertyType.NUMBER,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            {"used": []},
        )

        Usage.add_get_documentation(get_doc)
        Usage.add_get_documentation(get_jobs_doc)
        Usage.add_get_documentation(get_contingents_doc)

    @classmethod
    def handle_get(
        cls,
        path: str,
        project_oid: str | None = None,
        compute_project_id: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "jobs":
            if project_oid is None or compute_project_id is None:
                return {"used": None}
            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"used": None}
            if page is None and page_size is not None:
                page = 1
            elif page is not None and page_size is None:
                page_size = 20
            if page is None or page_size is None:
                jobs = db_manager.get_items(
                    Job,
                    search_filter={
                        "project_oid": str(project.db_id),
                        "compute_project_id": compute_project_id,
                    },
                )
            else:
                jobs = db_manager.get_items(
                    Job,
                    search_filter={
                        "project_oid": str(project.db_id),
                        "compute_project_id": compute_project_id,
                    },
                    sort_by={"job_id": -1},
                    page=page,
                    size=page_size,
                )
            return {
                "jobs": [job.json_repr() for job in jobs] if jobs is not None else []
            }

        if path == "used-contingents":
            if project_oid is None or compute_project_id is None:
                return {"used": None}
            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"used": None}

            all_resources = db_manager.get_items(
                Resource,
                search_filter={
                    "id": {"$in": [rv.resource_id for rv in project.granted_resources]}
                },
            )

            if all_resources is None:
                return {"used": None}

            all_resources_dict = {}
            for resource in all_resources:
                all_resources_dict[resource.id] = resource

            all_usage = db_manager.get_items(
                ResourceUsage,
                search_filter={
                    "project_oid": project_oid,
                    "compute_project_id": compute_project_id,
                },
            )
            if all_usage is None:
                return {"used": None}
            used = {}

            snapshot_helper = {}

            for usage in all_usage:
                if usage.resource_id not in used:
                    used[usage.resource_id] = []
                    for resource_value in [
                        rv
                        for rv in project.granted_resources
                        if rv.resource_id == usage.resource_id
                    ]:
                        used[usage.resource_id].append(
                            {
                                "start": resource_value.start,
                                "end": resource_value.end,
                                "value": 0,
                                "max": 0,
                            }
                        )
                for i in range(len(used[usage.resource_id])):
                    if (
                        used[usage.resource_id][i]["start"] <= usage.start
                        and used[usage.resource_id][i]["end"] >= usage.end
                    ):
                        resource = (
                            all_resources_dict[usage.resource_id]
                            if usage.resource_id in all_resources_dict
                            else None
                        )
                        if resource is None:
                            continue
                        if resource.resource_type == "cumulative":
                            used[usage.resource_id][i][
                                "value"
                            ] += usage.total_contingent()
                            used[usage.resource_id][i][
                                "max"
                            ] += usage.total_contingent()
                        elif resource.resource_type == "snapshot":
                            if (
                                f"{usage.resource_id}-{used[usage.resource_id][i]["start"]}-{used[usage.resource_id][i]["start"]}"
                                not in snapshot_helper
                                or snapshot_helper[
                                    f"{usage.resource_id}-{used[usage.resource_id][i]["start"]}-{used[usage.resource_id][i]["start"]}"
                                ]
                                < usage.start
                            ):
                                snapshot_helper[
                                    f"{usage.resource_id}-{used[usage.resource_id][i]["start"]}-{used[usage.resource_id][i]["start"]}"
                                ] = usage.start
                                used[usage.resource_id][i][
                                    "value"
                                ] = usage.total_contingent()
                            used[usage.resource_id][i]["max"] = max(
                                usage.total_contingent(),
                                used[usage.resource_id][i]["max"],
                            )

            return {"used": [{"resource_id": u, "phases": used[u]} for u in used]}

        if compute_project_id is None:
            return {"used": None}
        project = db_manager.get_item(Project, oid=path)
        if project is None:
            return {"used": None}

        all_usage = db_manager.get_items(
            ResourceUsage,
            search_filter={
                "project_oid": str(project.db_id),
                "compute_project_id": compute_project_id,
            },
        )
        if all_usage is None:
            return {"used": None}

        return {"used": [usage.json_repr() for usage in all_usage]}
