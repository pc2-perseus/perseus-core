from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from perseus.datamanager import SupportTicketMessageType, SupportTicketState


class Response(BaseModel):
    result: bool = Field(..., description="Whether the requested operation succeeded.")


class AndromedaTicketCreateResponse(BaseModel):
    result: bool = Field(..., description="Whether the requested operation succeeded.")
    message_oid: str | None = Field(
        default=None,
        description="Created initial support ticket message object id.",
    )


class DatabaseItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(
        default=None,
        alias="_id",
        description="Database object identifier.",
    )
    files: dict[str, str] = Field(
        default_factory=dict,
        description="Associated file identifiers mapped to stored file object ids.",
    )
    file_tags: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Tags associated with each stored file identifier.",
    )


class SupportTicketPayload(BaseModel):
    title: str = Field(..., description="Short ticket title.")
    state: SupportTicketState = Field(..., description="Current ticket state.")
    customer_oid: str = Field(..., description="Person object id of the customer.")
    owner_oid: str | None = Field(
        default=None,
        description="Person object id of the assigned support owner.",
    )
    queue: str | None = Field(default=None, description="Optional queue identifier.")
    project_oid: str | None = Field(
        default=None,
        description="Project object id related to the ticket.",
    )
    compute_project_id: str | None = Field(
        default=None,
        description="Compute project id within the referenced project.",
    )
    service_oids: list[str] = Field(
        default_factory=list,
        description="System status service object ids related to the ticket.",
    )
    job_id: int | None = Field(
        default=None,
        description="Optional job id related to the ticket.",
    )
    reminder: datetime | None = Field(
        default=None,
        description="Optional reminder timestamp in ISO 8601 format.",
    )
    merged_into_ticket_oid: str | None = Field(
        default=None,
        description="Optional target ticket object id if this ticket was merged.",
    )


class SupportTicketResponse(DatabaseItemResponse, SupportTicketPayload):
    pass


class SupportTicketMessagePayload(BaseModel):
    ticket_oid: str = Field(..., description="Support ticket object id.")
    subject: str = Field(..., description="Message subject.")
    body: str = Field(..., description="Message body content.")
    message_type: SupportTicketMessageType = Field(
        ..., description="Type of support ticket message."
    )
    created: datetime = Field(..., description="Creation timestamp in ISO 8601 format.")


class SupportTicketMessageResponse(DatabaseItemResponse, SupportTicketMessagePayload):
    pass


class TicketListResponse(BaseModel):
    tickets: list[SupportTicketResponse] = Field(
        default_factory=list,
        description="List of matching support tickets.",
    )


class TicketWithMessagesResponse(BaseModel):
    ticket: SupportTicketResponse = Field(
        ..., description="The requested support ticket."
    )
    messages: list[SupportTicketMessageResponse] = Field(
        default_factory=list,
        description="Messages associated with the requested support ticket.",
    )


class AndromedaTicketPayload(BaseModel):
    subject: str = Field(..., description="Ticket subject line.")
    body: str = Field(..., description="Initial ticket message body.")
    project_oid: str | None = Field(
        default=None,
        description="Optional project object id related to the issue.",
    )
    compute_project_id: str | None = Field(
        default=None,
        description="Optional compute project id within the referenced project.",
    )
    service_oids: list[str] = Field(
        default_factory=list,
        description="Related system status service object ids.",
    )
    job_id: int | None = Field(
        default=None,
        description="Optional related job id.",
    )
