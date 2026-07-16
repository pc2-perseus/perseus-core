from dataclasses import dataclass, field
from typing import Literal

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem

ResourceType = Literal["cumulative", "snapshot"]


@dataclass(kw_only=True)
class Resource(DatabaseItem):
    """
    This class represents a resource for a specific cluster.

    :param id: The id of the resource
    :type id: str
    :param cluster_id: The id of the corresponding cluster
    :type cluster_id: str
    :param name: The name of the resource
    :type name: str
    :param resource_type: The type of the resource
    :type resource_type: ResourceType
    :param display_unit: The optional display unit of the resource
    :type display_unit: str | None
    :param display_unit_factor: The factor used to convert the resource value to the display unit
    :type display_unit_factor: float
    :param parent_oid: The oid of the parent resource if existing
    :type parent_oid: str | None
    :param default_partitions: The list of default partitions this resource should allow access to
    :type default_partitions: list[str]
    :param trackable_resources: A list of trackable resources which will be billed when using this resource
    :type trackable_resources: list[str]
    :param minimum: The minimum value assignable to this resource
    :type minimum: int | None
    :param maximum: The maximum value assignable to this resource
    :type maximum: int | None
    :param default_value: The default value associated with this resource
    :type default_value: int | None
    """

    id: str
    cluster_id: str
    name: str
    resource_type: ResourceType
    display_unit: str | None = None
    display_unit_factor: float = 1
    parent_oid: str | None = None
    default_partitions: list[str] = field(default_factory=list)
    trackable_resources: list[str] = field(default_factory=list)
    minimum: int | None = None
    maximum: int | None = None
    default_value: int | None = None

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Resource._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "cluster_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "resource_type",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "parent_oid",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "default_partitions",
                    EndpointDocumentationPropertyType.ARRAY,
                ),
                EndpointDocumentationProperty(
                    "trackable_resources",
                    EndpointDocumentationPropertyType.ARRAY,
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
            ]
        )
        return base
