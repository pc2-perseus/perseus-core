from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Resource
from perseus.datamanager.Resource import ResourceType
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.services import BaseService


class ClusterResourceManager(BaseService):
    @classmethod
    def initialize(cls):
        pass

    @classmethod
    def get_post_documentation(cls) -> EndpointDocumentation:
        post_resource = EndpointDocumentation("resource", "Create or update a resource")
        post_resource.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "cluster_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "item_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_resource.add_response(
            200,
            "Resource was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_resource.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )

        return post_resource

    @classmethod
    def handle_post(
        cls,
        path: str,
        cluster_id: str | None = None,
        resource_id: str | None = None,
        item_id: str | None = None,
        name: str | None = None,
        resource_type: ResourceType | None = None,
        display_unit: str | None = None,
        display_unit_factor: float | None = None,
        **kwargs
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if resource_id is not None and cluster_id is not None:
            all_resources = db_manager.get_items(Resource, {"cluster_id": cluster_id})
            if all_resources is None:
                return {"result": False}
            resource = None
            for r in all_resources:
                if str(r.db_id) == resource_id:
                    resource = r
            if resource is None:
                return {"result": False}
            if name is not None:
                resource.name = name
            if resource_type is not None:
                resource.resource_type = resource_type
            resource.display_unit = display_unit
            if display_unit_factor is not None:
                resource.display_unit_factor = display_unit_factor
            oid = db_manager.add_item(resource)
            if oid is not None:
                return {"result": True}
        if (
            resource_id is None
            and item_id is not None
            and cluster_id is not None
            and name is not None
            and resource_type is not None
        ):
            resource = Resource(
                id=item_id,
                cluster_id=cluster_id,
                name=name,
                resource_type=resource_type,
                display_unit=display_unit,
                display_unit_factor=(
                    display_unit_factor if display_unit_factor is not None else 1
                ),
            )
            oid = db_manager.add_item(resource)
            if oid is not None:
                return {"result": True}

        raise HTTPException(status_code=400, detail="Invalid request")
