from dataclasses import dataclass, field

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .db_field import db_field


@dataclass(kw_only=True)
class PublicInformation(DatabaseItem):
    """
    This class represents the publicly visible information about a project.

    :param approval: Whether the project may be publicly visible
    :type approval: bool
    :param rejection_reason: The reason why the project cannot be publicly visible
    :type rejection_reason: str | None
    :param title: The public title of the project
    :type title: str | None
    :param description: The public description (abstract) of the project
    :type description: str | None
    :param links: An optional collection of links
    :type links: list[str]
    """

    approval: bool = True
    rejection_reason: str | None = None
    title: str | None = db_field(default=None, index=True, text_index=True)
    description: str | None = db_field(default=None, text_index=True)
    links: list[str] = field(default_factory=list)
    # image can be added as file (inherited from DatabaseItem)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = PublicInformation._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "approval", EndpointDocumentationPropertyType.BOOLEAN
                ),
                EndpointDocumentationProperty(
                    "rejection_reason",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "description",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "links",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
            ]
        )
        return base
