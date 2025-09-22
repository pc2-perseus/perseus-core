from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass


class ResourceValueOverwriteType(Enum):
    SET_PRIORITY = "SET_PRIORITY"
    SET_VALUE = "SET_VALUE"
    ADD_PARTITION = "ADD_PARTITION"
    REMOVE_PARTITION = "REMOVE_PARTITION"


@dataclass(kw_only=True)
class ResourceValueOverwrite(DatabaseItem):
    overwrite_id: str
    type: ResourceValueOverwriteType
    start: datetime
    end: datetime
    value: str | float | int | None
    comment: str | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["type"] = ResourceValueOverwriteType(self.type.value).name
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "ResourceValueOverwrite":
        kwargs["type"] = ResourceValueOverwriteType[kwargs["type"]]
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = datetime.fromisoformat(kwargs["end"])

        return ResourceValueOverwrite(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourceValueOverwrite._basic_openapi_documentation_property(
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
class ResourceValue(DatabaseItem):
    """
    This class represents requested or granted resources for a project.

    :param resource_id: The id of the resource that has been granted
    :type resource_id: str
    :param value: The value of the granted resource
    :type value: float
    :param start: From which date and time the resource can be used
    :type start: datetime
    :param end: To which date and time the resource can be used
    :type end: datetime
    :param compute_project_id: The id of the compute project
    :type compute_project_id: str | None
    :param partitions: A list of cluster partitions the resource value allows access to
    :type partitions: list[str]
    :param overwrites: Overwrites for the resource value
    :type overwrites: list[ResourceValueOverwrite]
    :param priority: Which priority the resource value is given
    :type priority: int
    :param blocked: If the resource is blocked or not
    :type blocked: bool
    """

    resource_id: str
    value: float
    start: datetime
    end: datetime
    compute_project_id: str | None = None
    partitions: list[str] = field(default_factory=list)
    overwrites: list[ResourceValueOverwrite] = field(default_factory=list)
    priority: int = 0
    blocked: bool = False

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat()
        data["overwrites"] = [overwrite.db_repr() for overwrite in self.overwrites]
        return data

    @classmethod
    def load(cls, **kwargs) -> "ResourceValue":
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = datetime.fromisoformat(kwargs["end"])
        kwargs["overwrites"] = (
            [
                ResourceValueOverwrite.load(
                    **kwargs_by_dataclass(ResourceValueOverwrite, **data)
                )
                for data in kwargs["overwrites"]
            ]
            if "overwrites" in kwargs
            else []
        )

        return ResourceValue(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourceValue._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "resource_id", EndpointDocumentationPropertyType.STRING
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
                    items=ResourceValueOverwrite.openapi_documentation_property(
                        include_id=True, include_files=True, include_file_tags=True
                    ),
                ),
                EndpointDocumentationProperty(
                    "priority", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "blocked", EndpointDocumentationPropertyType.BOOLEAN
                ),
            ]
        )
        return base
