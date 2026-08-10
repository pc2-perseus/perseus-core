from dataclasses import dataclass

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Funding(DatabaseItem):
    """
    This class represents the funding of a project by a funding agency
    (for example ministries, companies etc.).

    :param agency: The name of the funding agency
    :type agency: str
    :param identifier: The identifier of the funding (e.g. a grant number)
    :type identifier: str | None
    """

    agency: str
    identifier: str | None = None

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Funding._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "agency", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "identifier",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base
