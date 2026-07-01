from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from perseus.datamanager import DatabaseItem
from perseus.datamanager.kwargs_by_dataclass import kwargs_by_dataclass
from perseus.documentation import (
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class NodeResource(DatabaseItem):
    resource_id: str
    value: int | float
    seconds_required: int = 0

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = NodeResource._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "resource_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "seconds_required", EndpointDocumentationPropertyType.NUMBER
                ),
            ]
        )

        return base


@dataclass(kw_only=True)
class Node(DatabaseItem):
    node_name: str
    cluster_oid: str
    partitions: list[str] = field(default_factory=list)
    start: datetime
    end: Optional[datetime] = None
    available_resources: list[NodeResource] = field(default_factory=list)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        data["start"] = self.start.isoformat()

        if data["end"] is not None:
            data["end"] = self.end.isoformat()

        data["available_resources"] = [
            ressource.db_repr() for ressource in self.available_resources
        ]

        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = (
            datetime.fromisoformat(kwargs["end"])
            if "end" in kwargs and kwargs["end"] is not None
            else None
        )
        kwargs["available_resources"] = [
            NodeResource.load(**kwargs_by_dataclass(NodeResource, **data))
            for data in kwargs["available_resources"]
        ]

        return Node(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = Node._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "node_name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "cluster_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "partitions",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty("string"),
                ),
                EndpointDocumentationProperty(
                    "start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "end",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "available_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=NodeResource.openapi_documentation_property(
                        include_id=False,
                        include_files=False,
                        include_file_tags=False,
                        accept_null=False,
                    ),
                ),
            ]
        )

        return base
