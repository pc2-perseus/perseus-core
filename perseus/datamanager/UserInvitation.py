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
class UserInvitation(DatabaseItem):
    email: str
    created: datetime
    project_oid: str
    compute_project_id: str
    token: str

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["created"] = self.created.isoformat()
        return data

    def json_repr(self) -> dict[str, Any]:
        data = super().json_repr()
        data["created"] = self.created.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "UserInvitation":
        if isinstance(kwargs["created"], str):
            kwargs["created"] = datetime.fromisoformat(kwargs["created"])
        return UserInvitation(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = UserInvitation._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "email", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "created", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "token", EndpointDocumentationPropertyType.STRING
                ),
            ]
        )
        return base
