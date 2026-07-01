from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Any, Optional

from perseus.datamanager import DatabaseItem
from perseus.documentation import (
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

NodeAvailabilityState = Literal[
    "AVAILABLE",
    "DOWN",
    "DRAINED",
    "MAINTENANCE",
    "RESERVED",
    "ENERGY_SAVING",
]


@dataclass(kw_only=True)
class NodeAvailability(DatabaseItem):
    node_oid: str
    start: datetime
    end: Optional[datetime] = None
    state: NodeAvailabilityState
    responsibility: Optional[str] = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        data["start"] = self.start.isoformat()
        if self.end is not None:
            data["end"] = self.end.isoformat()

        return data

    @classmethod
    def load(cls, **kwargs) -> "NodeAvailability":
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])

        kwargs["end"] = (
            datetime.fromisoformat(kwargs["end"])
            if "end" in kwargs and kwargs["end"] is not None
            else None
        )

        return NodeAvailability(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = NodeAvailability._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "node_oid", EndpointDocumentationPropertyType.STRING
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
                    "state",
                    EndpointDocumentationPropertyType.STRING,
                    enum=[
                        "AVAILABLE",
                        "DOWN",
                        "DRAINED",
                        "MAINTENANCE",
                        "RESERVED",
                        "ENERGY_SAVING",
                    ],
                ),
                EndpointDocumentationProperty(
                    "responsibility",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )

        return base
