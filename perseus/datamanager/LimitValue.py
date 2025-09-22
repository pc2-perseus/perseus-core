from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass


class LimitValueOverwriteType(Enum):
    SET_VALUE = "SET_VALUE"


@dataclass(kw_only=True)
class LimitValueOverwrite(DatabaseItem):
    overwrite_id: str
    type: LimitValueOverwriteType
    start: datetime
    end: datetime
    value: str | float | int | None
    comment: str | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["type"] = LimitValueOverwriteType(self.type.value).name
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "LimitValueOverwrite":
        kwargs["type"] = LimitValueOverwriteType[kwargs["type"]]
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = datetime.fromisoformat(kwargs["end"])

        return LimitValueOverwrite(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = LimitValueOverwrite._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "overwrite_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "type",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "end", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "comment",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base


@dataclass(kw_only=True)
class LimitValue(DatabaseItem):
    """
    This class represents a certain limitation that was defined for a particular project.

    :param limit_id: ID of the limit
    :type limit_id: str
    :param value: The value of the limit
    :type value: float
    :param start: From which date and time the limit applies
    :type start: datetime
    :param end: To which date and time the limit applies
    :type end: datetime
    :param affected_users: The users (usernames) which are affected by the limit
    :type affected_users: list[str] | None = None
    :param overwrites: Overwrites for the limit value
    :type overwrites: list[LimitValueOverwrite]
    """

    limit_id: str
    value: float
    start: datetime
    end: datetime
    affected_users: list[str] | None = None
    compute_project_id: str | None = None
    overwrites: list[LimitValueOverwrite] = field(default_factory=list)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat()
        data["overwrites"] = [overwrite.db_repr() for overwrite in self.overwrites]
        return data

    @classmethod
    def load(cls, **kwargs) -> "LimitValue":
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = datetime.fromisoformat(kwargs["end"])
        kwargs["overwrites"] = (
            [
                LimitValueOverwrite.load(
                    **kwargs_by_dataclass(LimitValueOverwrite, **data)
                )
                for data in kwargs["overwrites"]
            ]
            if "overwrites" in kwargs
            else []
        )

        return LimitValue(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = LimitValue._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "limit_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value",
                    EndpointDocumentationPropertyType.NUMBER,
                ),
                EndpointDocumentationProperty(
                    "start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "end", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "affected_users",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "compute_project_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "partitions",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "overwrites",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=LimitValueOverwrite.openapi_documentation_property(
                        include_id=True, include_files=True, include_file_tags=True
                    ),
                ),
            ]
        )
        return base
