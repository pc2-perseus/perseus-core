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
class SSHKey(DatabaseItem):
    """
    This class represents a public SSH key that belongs to a person.

    :param name: Display name of the SSH key
    :type name: str
    :param pub_ssh_key: The public SSH key value
    :type pub_ssh_key: str
    :param created_at: Creation date and time in UTC
    :type created_at: datetime
    :param invalid_at: Date and time when key expires or was invalidated
    :type invalid_at: datetime | None
    :param person_oid: The owning person ObjectId as string
    :type person_oid: str
    """

    name: str
    pub_ssh_key: str
    created_at: datetime
    invalid_at: datetime | None = None
    person_oid: str

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["created_at"] = self.created_at.isoformat()
        data["invalid_at"] = (
            self.invalid_at.isoformat() if self.invalid_at is not None else None
        )
        return data

    @classmethod
    def load(cls, **kwargs) -> "SSHKey":
        kwargs["created_at"] = datetime.fromisoformat(kwargs["created_at"])
        kwargs["invalid_at"] = (
            datetime.fromisoformat(kwargs["invalid_at"])
            if kwargs["invalid_at"] is not None
            else None
        )
        return SSHKey(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = SSHKey._basic_openapi_documentation_property(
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
                    "pub_ssh_key", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "created_at", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "invalid_at",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "person_oid", EndpointDocumentationPropertyType.STRING
                ),
            ]
        )
        return base
