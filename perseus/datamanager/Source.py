from dataclasses import dataclass
from datetime import datetime
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Source(DatabaseItem):
    """
    This class represents the source of a project fetch.

    :param name: The name of the source
    :type name: str
    :param foreign_id: The id provided from the source
    :type foreign_id: int | str
    :param created: The creation date and time of the element by the source
    :type created: datetime
    :param raw: The raw data that the source sent
    :type raw: dict[str, Any]
    """

    name: str
    foreign_id: int | str
    created: datetime
    is_followup: bool = False
    predecessor_id: str | None = None
    raw: dict[str, Any]

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["created"] = self.created.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "Source":
        kwargs["created"] = datetime.fromisoformat(kwargs["created"])
        return Source(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Source._basic_openapi_documentation_property(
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
                    "foreign_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NUMBER,
                ),
                EndpointDocumentationProperty(
                    "created", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "is_followup", EndpointDocumentationPropertyType.BOOLEAN
                ),
                EndpointDocumentationProperty(
                    "predecessor_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "raw", EndpointDocumentationPropertyType.OBJECT
                ),
            ]
        )
        return base
