from dataclasses import dataclass, field

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Institute(DatabaseItem):
    """
    This class represents an institute like a department / scientific institute.

    :param name: The name of the institute
    :type name: str
    :param secondary_names: The secondary names of the institute
    :type secondary_names: list[str]
    :param organization_id: The id of the corresponding organization
    :type organization_id: str
    """

    name: str
    secondary_names: list[str] = field(default_factory=list)
    organization_id: str | None = None

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Institute._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "secondary_names",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ),
                EndpointDocumentationProperty(
                    "organization_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )

        return base
