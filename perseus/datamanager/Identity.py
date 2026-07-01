from dataclasses import dataclass
from datetime import datetime
from typing import Any

from perseus.datamanager import DatabaseItem
from perseus.datamanager.db_field import db_field
from perseus.documentation import (
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class Identity(DatabaseItem):
    """
    This class represents an external identity of a user.

    :param external_id: The id/sub of the identity
    :type external_id: str
    :param provider: The provider of the identity
    :type provider: str
    :param linked_at: The date and time when the identity was linked
    :type linked_at: datetime
    """

    external_id: str = db_field(unique=True, sparse=True)
    provider: str = db_field(index=True)
    linked_at: datetime | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        if data["linked_at"] is not None:
            data["linked_at"] = self.linked_at.isoformat()

        return data

    @classmethod
    def load(cls, **kwargs):
        if kwargs["linked_at"] is not None:
            kwargs["linked_at"] = datetime.fromisoformat(kwargs["linked_at"])

        return Identity(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = Identity._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "external_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "provider", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "linked_at",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )

        return base
