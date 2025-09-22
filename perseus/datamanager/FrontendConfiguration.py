from dataclasses import dataclass, field

from perseus.datamanager import DatabaseItem

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class FrontendConfiguration(DatabaseItem):
    project_type_colors: dict[str, str | None] = field(default_factory=dict)
    state_event_colors: dict[str, str | None] = field(default_factory=dict)
    state_event_names: dict[str, str | None] = field(default_factory=dict)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = FrontendConfiguration._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "project_type_colors", EndpointDocumentationPropertyType.OBJECT
                ),
                EndpointDocumentationProperty(
                    "state_event_colors", EndpointDocumentationPropertyType.OBJECT
                ),
                EndpointDocumentationProperty(
                    "state_event_names",
                    EndpointDocumentationPropertyType.OBJECT,
                ),
            ]
        )

        return base
