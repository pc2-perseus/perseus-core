from dataclasses import dataclass
from typing import Any

from perseus.datamanager.DatabaseItem import DatabaseItem
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class AndromedaConfiguration(DatabaseItem):
    """
    This class represents the configuration for Andromeda.

    :param enabled_modules: A list of enabled Andromeda modules
    :type id: list[str]
    :param module_configurations: The configuration of individual modules
    :type module_configurations: dict[str, Any]
    """

    enabled_modules: list[str]
    module_configurations: dict[str, Any]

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
                    "enabled_modules",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "module_configurations",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.OBJECT
                    ),
                ),
            ]
        )
        return base
