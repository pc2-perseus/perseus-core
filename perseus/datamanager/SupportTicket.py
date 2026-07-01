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


class SupportTicketState(Enum):
    NEW = "NEW"
    OPEN = "OPEN"
    CLOSED_SUCCESS = "CLOSED_SUCCESS"
    CLOSED_FAIL = "CLOSED_FAIL"
    REMOVED = "REMOVED"
    SPAM = "SPAM"
    REMINDER = "REMINDER"
    MERGED = "MERGED"


@dataclass(kw_only=True)
class SupportTicket(DatabaseItem):
    title: str
    state: SupportTicketState = field(metadata={"db": {"index": True}})
    customer_oid: str = field(metadata={"db": {"index": True}})
    owner_oid: str | None = field(
        default=None, metadata={"db": {"index": True, "sparse": True}}
    )
    queue: str | None = None
    project_oid: str | None = field(
        default=None, metadata={"db": {"index": True, "sparse": True}}
    )
    compute_project_id: str | None = field(
        default=None, metadata={"db": {"index": True, "sparse": True}}
    )
    service_oids: list[str] = field(default_factory=list)
    job_id: int | None = None
    reminder: datetime | None = None
    merged_into_ticket_oid: str | None = field(
        default=None, metadata={"db": {"index": True, "sparse": True}}
    )

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["state"] = self.state.value
        if data["reminder"] is not None:
            data["reminder"] = self.reminder.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "SupportTicket":
        if kwargs.get("reminder") is not None and not isinstance(
            kwargs["reminder"], datetime
        ):
            kwargs["reminder"] = datetime.fromisoformat(kwargs["reminder"])
        if kwargs.get("state") is not None and not isinstance(
            kwargs["state"], SupportTicketState
        ):
            kwargs["state"] = SupportTicketState(kwargs["state"])
        return SupportTicket(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = SupportTicket._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        nullable_string = (
            EndpointDocumentationPropertyType.STRING,
            EndpointDocumentationPropertyType.NULL,
        )
        nullable_number = (
            EndpointDocumentationPropertyType.NUMBER,
            EndpointDocumentationPropertyType.NULL,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "title", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "state",
                    EndpointDocumentationPropertyType.STRING,
                    enum=[state.value for state in SupportTicketState],
                ),
                EndpointDocumentationProperty(
                    "customer_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty("owner_oid", *nullable_string),
                EndpointDocumentationProperty("queue", *nullable_string),
                EndpointDocumentationProperty("project_oid", *nullable_string),
                EndpointDocumentationProperty("compute_project_id", *nullable_string),
                EndpointDocumentationProperty(
                    "service_oids",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty("job_id", *nullable_number),
                EndpointDocumentationProperty("reminder", *nullable_string),
                EndpointDocumentationProperty(
                    "merged_into_ticket_oid", *nullable_string
                ),
            ]
        )
        return base
