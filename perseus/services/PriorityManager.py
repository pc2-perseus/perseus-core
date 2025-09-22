from typing import Any

from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)
from perseus.datamanager import DatabaseManager, ResourcePriority

from .BaseService import BaseService


class PriorityManager(BaseService):
    @classmethod
    def initialize(cls):
        PriorityManager.add_permission(CoreRoleName.OWNER)
        PriorityManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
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
                    },
                    {
                        "_id": "23456789abcd",
                        "priority_id": "normal",
                        "value": 0,
                    },
                    {
                        "_id": "3456789abcde",
                        "priority_id": "high",
                        "value": 10,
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

    @classmethod
    def handle_post(
        cls,
        path: str,
        priority_id: str | None = None,
        value: int | None = None,
        **kwargs
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "create":
            if priority_id is None or value is None:
                return {"result": False}
            return {
                "result": db_manager.add_item(
                    ResourcePriority(priority_id=priority_id, value=value)
                )
                is not None
            }
        resource_priority = db_manager.get_item(ResourcePriority, oid=path)
        if resource_priority is None:
            return {"result": False}
        if priority_id is not None:
            resource_priority.priority_id = priority_id
        if value is not None:
            resource_priority.value = value
        return {"result": db_manager.add_item(resource_priority) is not None}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        resource_priority = db_manager.get_item(ResourcePriority, oid=path)
        if resource_priority is None:
            return {"result": False}
        return {"result": db_manager.delete_item(resource_priority) is True}
