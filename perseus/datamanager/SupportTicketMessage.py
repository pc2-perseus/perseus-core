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


class SupportTicketMessageType(Enum):
    INCOMING = "INCOMING"
    OUTGOING_AUTO = "OUTGOING_AUTO"
    OUTGOING_MANUAL = "OUTGOING_MANUAL"
    NOTE = "NOTE"
    DRAFT = "DRAFT"


@dataclass(kw_only=True)
class SupportTicketMessage(DatabaseItem):
    ticket_oid: str = field(metadata={"db": {"index": True}})
    subject: str
    body: str
    message_type: SupportTicketMessageType
    created: datetime = field(metadata={"db": {"index": True}})

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["message_type"] = self.message_type.value
        data["created"] = self.created.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "SupportTicketMessage":
        if kwargs.get("created") is not None and not isinstance(
            kwargs["created"], datetime
        ):
            kwargs["created"] = datetime.fromisoformat(kwargs["created"])
        if kwargs.get("message_type") is not None and not isinstance(
            kwargs["message_type"], SupportTicketMessageType
        ):
            kwargs["message_type"] = SupportTicketMessageType(kwargs["message_type"])
        return SupportTicketMessage(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = SupportTicketMessage._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "ticket_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "subject", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "body", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "message_type",
                    EndpointDocumentationPropertyType.STRING,
                    enum=[
                        message_type.value for message_type in SupportTicketMessageType
                    ],
                ),
                EndpointDocumentationProperty(
                    "created", EndpointDocumentationPropertyType.STRING
                ),
            ]
        )
        return base
