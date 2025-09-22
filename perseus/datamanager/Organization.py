from dataclasses import dataclass, field
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass
from .Location import Location


@dataclass(kw_only=True)
class Organization(DatabaseItem):
    """
    This class represents an organization like a university.

    :param name: The name of the organization
    :type name: str
    :param secondary_names: The secondary names of the organization
    :type secondary_names: list[str]
    :param location: The location of the organization
    :type location: Location
    """

    name: str
    secondary_names: list[str] = field(default_factory=list)
    location: Location

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["location"] = self.location.db_repr()
        return data

    @classmethod
    def load(cls, **kwargs) -> "Organization":
        kwargs["location"] = Location.load(
            **kwargs_by_dataclass(Location, **kwargs["location"])
        )
        return Organization(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Organization._basic_openapi_documentation_property(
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
                Location.openapi_documentation_property(),
            ]
        )

        return base
