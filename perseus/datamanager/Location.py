from dataclasses import dataclass
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .Country import Country
from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Location(DatabaseItem):
    """
    This class represents a certain location.

    :param country: The country of the location
    :type country: Country
    :param state: The state of the location
    :type state: str | None
    :param postal_code: The postal code of the location
    :type postal_code: str | None
    :param city: The city of the location
    :type city: str | None
    :param street: The street of the location
    :type street: str | None
    """

    country: Country
    state: str | None = None
    postal_code: str | None = None
    city: str | None = None
    street: str | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["country"] = Country(self.country.value).name
        return data

    @classmethod
    def load(cls, **kwargs) -> "Location":
        kwargs["country"] = Country[kwargs["country"]]
        return Location(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Location._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "country", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "state",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "postal_code",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "city",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "street",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base
