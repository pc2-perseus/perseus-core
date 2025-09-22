from dataclasses import dataclass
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
    """

    id: str
    cluster_id: str
    name: str
    resource_type: ResourceType
    display_unit: str | None = None
    display_unit_factor: float = 1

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
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor", EndpointDocumentationPropertyType.NUMBER
                ),
            ]
        )
        return base
