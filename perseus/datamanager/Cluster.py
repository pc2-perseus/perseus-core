from dataclasses import dataclass

from perseus.datamanager.DatabaseItem import DatabaseItem
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class Cluster(DatabaseItem):
    """
    This class represents a cluster in the HPC centre.

    :param id: The id of the cluster
    :type id: str
    :param name: The name of the cluster
    :type name: str
    :param is_active: Indicates whether the cluster is currently active
    :type is_active: bool
    """

    id: str
    name: str
    is_active: bool = True

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Cluster._basic_openapi_documentation_property(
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
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "is_active", EndpointDocumentationPropertyType.BOOLEAN
                ),
            ]
        )
        return base
