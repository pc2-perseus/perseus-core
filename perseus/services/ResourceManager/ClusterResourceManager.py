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


def validate_parent_oid(
    parent_oid: str | None,
    resources: list[Resource],
    resource_oid: str | None = None,
) -> None:
    if parent_oid is None:
        return

    resources_by_oid = {str(resource.db_id): resource for resource in resources}
    visited_oids = set()
    current_oid = parent_oid

    while current_oid is not None:
        if current_oid == resource_oid:
            raise HTTPException(
                status_code=400,
                detail="Resource cannot be its own parent",
            )

        if current_oid in visited_oids:
            raise HTTPException(
                status_code=400,
                detail="Resource parent hierarchy contains a cycle",
            )

        visited_oids.add(current_oid)

        current_resource = resources_by_oid.get(current_oid)
        if current_resource is None:
            raise HTTPException(
                status_code=400,
                detail="Parent resource does not exist",
            )

        current_oid = current_resource.parent_oid


def validate_resource_value_bounds(
    minimum: int | None,
    maximum: int | None,
    default_value: int | None,
) -> None:
    if minimum is not None and maximum is not None and minimum > maximum:
        raise HTTPException(
            status_code=400,
            detail="Minimum cannot be greater than maximum",
        )

    if default_value is not None and minimum is not None and default_value < minimum:
        raise HTTPException(
            status_code=400,
            detail="Default value cannot be less than minimum",
        )

    if default_value is not None and maximum is not None and default_value > maximum:
        raise HTTPException(
            status_code=400,
            detail="Default value cannot be greater than maximum",
        )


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
                EndpointDocumentationProperty(
                    "parent_oid",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "default_partitions",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "trackable_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "minimum",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "maximum",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "default_value",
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
        parent_oid: str | None = None,
        default_partitions: list[str] | None = None,
        trackable_resources: list[str] | None = None,
        minimum: int | None = None,
        maximum: int | None = None,
        default_value: int | None = None,
        **kwargs,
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

            validate_parent_oid(parent_oid, all_resources, resource_id)
            validate_resource_value_bounds(
                minimum if minimum is not None else resource.minimum,
                maximum if maximum is not None else resource.maximum,
                default_value if default_value is not None else resource.default_value,
            )

            if parent_oid is not None:
                resource.parent_oid = parent_oid
            if default_partitions is not None:
                resource.default_partitions = default_partitions
            if trackable_resources is not None:
                resource.trackable_resources = trackable_resources
            if minimum is not None:
                resource.minimum = minimum
            if maximum is not None:
                resource.maximum = maximum
            if default_value is not None:
                resource.default_value = default_value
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
            all_resources = (
                db_manager.get_items(Resource, {"cluster_id": cluster_id}) or []
            )

            validate_parent_oid(parent_oid, all_resources)
            validate_resource_value_bounds(minimum, maximum, default_value)

            resource = Resource(
                id=item_id,
                cluster_id=cluster_id,
                name=name,
                resource_type=resource_type,
                display_unit=display_unit,
                display_unit_factor=(
                    display_unit_factor if display_unit_factor is not None else 1
                ),
                parent_oid=parent_oid,
                default_partitions=default_partitions or [],
                trackable_resources=trackable_resources or [],
                minimum=minimum,
                maximum=maximum,
                default_value=default_value,
            )
            oid = db_manager.add_item(resource)
            if oid is not None:
                return {"result": True}

        raise HTTPException(status_code=400, detail="Invalid request")
