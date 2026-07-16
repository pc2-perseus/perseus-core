import re
from dataclasses import dataclass

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class ResourcePriority(DatabaseItem):
    priority_id: str
    value: int
    indicator_color: str | None = None

    def __post_init__(self):
        if self.indicator_color is not None and not re.fullmatch(
            r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", self.indicator_color
        ):
            raise ValueError(
                f"indicator_color must be a hex color string (e.g. #RGB or #RRGGBB), got: {self.indicator_color!r}"
            )

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourcePriority._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "priority_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "indicator_color", EndpointDocumentationPropertyType.STRING
                ),
            ]
        )

        return base
