from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    Project,
    ResourcePriority,
    ResourceValue,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService


class PriorityManager(BaseService):
    @classmethod
    def initialize(cls):
        PriorityManager.add_permission(CoreRoleName.OWNER)
        PriorityManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        PriorityManager.add_permission(CoreRoleName.SUPPORT_L1)
        PriorityManager.add_permission(CoreRoleName.SUPPORT_L2)
        PriorityManager.add_permission(CoreRoleName.SUPPORT_L3)
        PriorityManager.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        PriorityManager.add_permission(CoreRoleName.ALLOCATION_BOARD_CHAIR)
        PriorityManager.add_permission(CoreRoleName.ALLOCATION_BOARD_DELEGATE)
        PriorityManager.add_frontend_menu_item("Priority Manager", "FormatListNumbered")

        get_doc = EndpointDocumentation("all", "Get all resource priorities")
        get_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "resource_priorities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourcePriority.openapi_documentation_property(),
                ),
            ],
            {
                "resource_priorities": [
                    {
                        "_id": "123456789abc",
                        "priority_id": "low",
                        "value": -10,
                        "indicator_color": "#12ABCF",
                    },
                    {
                        "_id": "23456789abcd",
                        "priority_id": "normal",
                        "value": 0,
                        "indicator_color": "BEEF67",
                    },
                    {
                        "_id": "3456789abcde",
                        "priority_id": "high",
                        "value": 10,
                        "indicator_color": "FACE42",
                    },
                ]
            },
        )

        post_doc_create = EndpointDocumentation(
            "create",
            "Create a new resource priority",
            EndpointDocumentationProperty(
                "payload",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "priority_id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "value", EndpointDocumentationPropertyType.NUMBER
                    ),
                    EndpointDocumentationProperty(
                        "indicator_color", EndpointDocumentationPropertyType.STRING
                    ),
                ],
            ),
        )
        post_doc_create.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
            ],
            {"result": True},
        )

        post_doc_update = EndpointDocumentation(
            "{resource_priority_oid}",
            "Update a resource priority",
            EndpointDocumentationProperty(
                "payload",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "priority_id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "value", EndpointDocumentationPropertyType.NUMBER
                    ),
                    EndpointDocumentationProperty(
                        "indicator_color", EndpointDocumentationPropertyType.STRING
                    ),
                ],
            ),
        )
        post_doc_update.add_parameter(
            EndpointDocumentationParameter(
                "resource_priority_oid",
                description="The oid of the resource_priority",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        post_doc_update.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
            ],
            {"result": True},
        )

        post_doc_resource_priority = EndpointDocumentation(
            "resource-priority",
            "Update the priority value of the currently active granted resource for a project",
            EndpointDocumentationProperty(
                "payload",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "project_oid", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "compute_project_id",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                    EndpointDocumentationProperty(
                        "resource_id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        name="priority",
                        description="An integer value or the priority_id of a ResourcePriority object",
                        types=(
                            EndpointDocumentationPropertyType.STRING,
                            EndpointDocumentationPropertyType.NUMBER,
                        ),
                    ),
                ],
            ),
        )
        post_doc_resource_priority.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
            ],
            {"result": True},
        )
        post_doc_resource_priority.add_response(
            400,
            "Missing required parameters",
        )
        post_doc_resource_priority.add_response(
            404,
            "Project not found, no matching active resource found, or the provided priority_id does not exist",
        )
        post_doc_resource_priority.add_response(
            409,
            "Multiple matching active resources found",
        )

        delete_doc = EndpointDocumentation(
            "{resource_priority_oid}",
            "Delete a resource priority",
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "resource_priority_oid",
                description="The oid of the resource_priority",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        delete_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
            ],
            {"result": True},
        )

        PriorityManager.add_get_documentation(get_doc)
        PriorityManager.add_post_documentation(post_doc_create)
        PriorityManager.add_post_documentation(post_doc_update)
        PriorityManager.add_post_documentation(post_doc_resource_priority)
        PriorityManager.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "all":
            db_manager = DatabaseManager()
            resource_priorities = db_manager.get_items(ResourcePriority)
            return {
                "resource_priorities": (
                    [rp.json_repr() for rp in resource_priorities]
                    if resource_priorities is not None
                    else []
                )
            }

        raise HTTPException(status_code=404, detail="Path not found")

    @classmethod
    def handle_post(
        cls,
        path: str,
        priority_id: str | None = None,
        value: int | None = None,
        indicator_color: str | None = None,
        project_oid: str | None = None,
        compute_project_id: str | None = None,
        resource_id: str | None = None,
        priority: str | int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "create":
            if priority_id is None or value is None:
                return {"result": False}
            return {
                "result": db_manager.add_item(
                    ResourcePriority(
                        priority_id=priority_id,
                        value=value,
                        indicator_color=indicator_color,
                    )
                )
                is not None
            }

        if path == "resource-priority":
            return cls._handle_post_priority(
                project_oid=project_oid,
                compute_project_id=compute_project_id,
                resource_id=resource_id,
                priority=priority,
            )

        resource_priority = db_manager.get_item(ResourcePriority, oid=path)
        if resource_priority is None:
            return {"result": False}
        if priority_id is not None:
            resource_priority.priority_id = priority_id
        if value is not None:
            resource_priority.value = value
        resource_priority.indicator_color = indicator_color
        return {"result": db_manager.add_item(resource_priority) is not None}

    @classmethod
    def _handle_post_priority(
        cls,
        project_oid: str | None = None,
        compute_project_id: str | None = None,
        resource_id: str | None = None,
        priority: str | int | None = None,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()

        if (
            project_oid is None
            or compute_project_id is None
            or resource_id is None
            or priority is None
        ):
            raise HTTPException(status_code=400, detail="Missing parameters")

        # if the priority is a str, search for matching ResourcePriority
        if isinstance(priority, str):
            resource_priority = db_manager.get_item(
                ResourcePriority,
                search_filter={
                    "priority_id": priority,
                },
            )
            if resource_priority is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Resource priority with ID {priority} not found",
                )

            priority = resource_priority.value

        project = db_manager.get_item(Project, oid=project_oid)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        now = datetime.now(tz=timezone.utc)
        granted_resources = project.granted_resources

        matching_resources: list[ResourceValue] = []
        for granted_resource in granted_resources:
            if granted_resource.compute_project_id != compute_project_id:
                continue
            if granted_resource.resource_id != resource_id:
                continue
            if granted_resource.start > now or granted_resource.end < now:
                continue

            matching_resources.append(granted_resource)

        if len(matching_resources) == 0:
            raise HTTPException(status_code=404, detail="No matching resource found")

        if len(matching_resources) > 1:
            raise HTTPException(
                status_code=409, detail="Multiple matching resources found"
            )

        matching_resource = matching_resources[0]
        matching_resource.priority = priority

        db_manager.add_item(project)

        return {"result": True}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        resource_priority = db_manager.get_item(ResourcePriority, oid=path)
        if resource_priority is None:
            return {"result": False}
        return {"result": db_manager.delete_item(resource_priority) is True}
