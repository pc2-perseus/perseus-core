from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    Person,
    Project,
    Resource,
    ResourceUsage,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName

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

        get_contingents_doc = EndpointDocumentation(
            "used-contingents",
            "Get used contingents per resource for a compute project, "
            "or per project for a person",
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the project. Required together with "
                "compute_project_id unless person_oid is given instead.",
                required=False,
            )
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project_id",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The compute project id within the project. Required together "
                "with project_oid unless person_oid is given instead.",
                required=False,
            )
        )
        get_contingents_doc.add_parameter(
            EndpointDocumentationParameter(
                "person_oid",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the person to get used contingents for, "
                "broken down by project. Alternative to project_oid and "
                "compute_project_id.",
                required=False,
            )
        )
        get_contingents_doc.add_response(
            200,
            "Used contingents were retrieved successfully. If person_oid was "
            "given, `used` maps each project object id the person has usage "
            "in to a list of {resource_id, value} entries. Otherwise, `used` "
            "is a list of {resource_id, phases} entries for the requested "
            "compute project.",
            [
                EndpointDocumentationProperty(
                    "used",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.OBJECT,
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
                    properties=[
                        EndpointDocumentationProperty(
                            "{project_oid}",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items",
                                EndpointDocumentationPropertyType.OBJECT,
                                properties=[
                                    EndpointDocumentationProperty(
                                        "resource_id",
                                        EndpointDocumentationPropertyType.STRING,
                                    ),
                                    EndpointDocumentationProperty(
                                        "value",
                                        EndpointDocumentationPropertyType.NUMBER,
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            ],
            {"used": []},
        )
        get_contingents_doc.add_response(
            404,
            "The person given by person_oid was not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Person not found"},
        )

        Usage.add_get_documentation(get_doc)
        Usage.add_get_documentation(get_contingents_doc)

    @classmethod
    def handle_get(
        cls,
        path: str,
        project_oid: str | None = None,
        compute_project_id: str | None = None,
        person_oid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "used-contingents":
            if (
                (
                    project_oid is None
                    and compute_project_id is None
                    and person_oid is None
                )
                or (compute_project_id is None and person_oid is None)
                or (project_oid is None and person_oid is None)
            ):
                return {"used": None}

            if person_oid is not None:
                person = db_manager.get_item(Person, oid=person_oid)
                if person is None:
                    raise HTTPException(status_code=404, detail="Person not found")

                resource_usage = db_manager.get_items(
                    ResourceUsage, search_filter={"user": person.username}
                )

                if resource_usage is None:
                    return {"used": None}

                usage: dict[str, list[dict[str, Any]]] = {}
                for ru in resource_usage:
                    project_usage = usage.setdefault(ru.project_oid, [])
                    project_usage.append(
                        {
                            "resource_id": ru.resource_id,
                            "value": ru.total_contingent(),
                        }
                    )

                return {"used": usage}

            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"used": None}

            all_resources = db_manager.get_items(Resource)

            if all_resources is None:
                return {"used": None}

            resources_by_id = {}
            resources_by_db_id = {}
            for resource in all_resources:
                resources_by_id[resource.id] = resource
                resources_by_db_id[str(resource.db_id)] = resource

            granted_resource_ids = {
                resource_value.resource_id
                for resource_value in project.granted_resources
            }

            def phase_resource_id(resource_id: str) -> str | None:
                if resource_id in granted_resource_ids:
                    return resource_id

                resource = resources_by_id.get(resource_id)
                visited_db_ids = set()
                while resource is not None:
                    resource_db_id = str(resource.db_id)
                    if resource_db_id in visited_db_ids:
                        return None
                    visited_db_ids.add(resource_db_id)

                    if resource.parent_oid is None:
                        return None
                    parent = resources_by_db_id.get(str(resource.parent_oid))
                    if parent is None:
                        return None
                    if parent.id in granted_resource_ids:
                        return parent.id
                    resource = parent

                return None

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
                    phase_owner_id = phase_resource_id(usage.resource_id)
                    for resource_value in [
                        rv
                        for rv in project.granted_resources
                        if rv.resource_id == phase_owner_id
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
                        resource = resources_by_id.get(usage.resource_id)
                        if resource is None:
                            continue
                        if resource.resource_type == "cumulative":
                            used[usage.resource_id][i]["value"] += (
                                usage.total_contingent()
                            )
                            used[usage.resource_id][i]["max"] += (
                                usage.total_contingent()
                            )
                        elif resource.resource_type == "snapshot":
                            if (
                                f"{usage.resource_id}-{used[usage.resource_id][i]['start']}-{used[usage.resource_id][i]['start']}"
                                not in snapshot_helper
                                or snapshot_helper[
                                    f"{usage.resource_id}-{used[usage.resource_id][i]['start']}-{used[usage.resource_id][i]['start']}"
                                ]
                                < usage.start
                            ):
                                snapshot_helper[
                                    f"{usage.resource_id}-{used[usage.resource_id][i]['start']}-{used[usage.resource_id][i]['start']}"
                                ] = usage.start
                                used[usage.resource_id][i]["value"] = (
                                    usage.total_contingent()
                                )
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
