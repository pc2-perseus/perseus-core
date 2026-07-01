from dataclasses import dataclass, field
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class ComputeProject(DatabaseItem):
    """
    This class represents a compute project inside PERSEUS.

    :param compute_project_id: The id of the compute project
    :type compute_project_id: str
    :param member_ids: The ids of the members that are allowed to compute on the project
    :type member_ids: list[str]
    :param custom_fields: Custom fields for the compute project
    :type custom_fields: dict[str, Any]
    """

    compute_project_id: str
    member_ids: list[str] = field(default_factory=list)
    custom_fields: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ComputeProject._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "member_ids",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "custom_fields",
                    EndpointDocumentationPropertyType.OBJECT,
                ),
            ]
        )

        return base
