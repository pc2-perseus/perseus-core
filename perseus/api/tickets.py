from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from perseus.datamanager import (
    DatabaseManager,
    Role,
    SupportTicket,
    SupportTicketMessage,
    SupportTicketMessageType,
    SupportTicketState,
)
from perseus.model import (
    AndromedaTicketCreateResponse,
    AndromedaTicketPayload,
    Response,
    SupportTicketMessagePayload,
    SupportTicketMessageResponse,
    SupportTicketPayload,
    SupportTicketResponse,
    TicketListResponse,
    TicketWithMessagesResponse,
)
from perseus.security import get_user_from_headers
from perseus.services.TicketManager import DatabaseTicketManager, TicketManager

router: APIRouter = APIRouter(tags=["Support Tickets"])


def initialize_permissions():
    db_manager = DatabaseManager()

    for role_name in TicketManager.roles():
        role = db_manager.get_item(Role, search_filter={"name": role_name.value})
        if role is None:
            continue

        role.add_permission("GET", "/service/TicketManager/*")
        role.add_permission("POST", "/service/TicketManager/*")

        db_manager.add_item(role)


def get_ticket_manager() -> TicketManager:
    return DatabaseTicketManager()


def convert_ticket_payload(payload: SupportTicketPayload) -> SupportTicket:
    return SupportTicket(
        title=payload.title,
        state=payload.state,
        customer_oid=payload.customer_oid,
        owner_oid=payload.owner_oid,
        queue=payload.queue,
        project_oid=payload.project_oid,
        compute_project_id=payload.compute_project_id,
        service_oids=payload.service_oids,
        job_id=payload.job_id,
        reminder=payload.reminder,
        merged_into_ticket_oid=payload.merged_into_ticket_oid,
    )


def convert_message_payload(
    payload: SupportTicketMessagePayload,
) -> SupportTicketMessage:
    return SupportTicketMessage(
        ticket_oid=payload.ticket_oid,
        subject=payload.subject,
        body=payload.body,
        message_type=payload.message_type,
        created=payload.created,
    )


@router.post(
    "/service/TicketManager/ticket/new",
    response_model=Response,
    summary="Create a new support ticket",
)
def create_ticket(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    payload: SupportTicketPayload,
) -> Response:
    return Response(result=ticket_manager.add(convert_ticket_payload(payload)))


@router.post(
    "/service/TicketManager/ticket/{ticket_oid}",
    response_model=Response,
    summary="Update an existing support ticket",
)
def update_ticket(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    ticket_oid: str,
    payload: SupportTicketPayload,
) -> Response:
    existing_ticket = ticket_manager.find(ticket_oid)
    if existing_ticket is None:
        raise HTTPException(status_code=404, detail="Support ticket not found")

    return Response(
        result=ticket_manager.update(existing_ticket, convert_ticket_payload(payload))
    )


@router.get(
    "/service/TicketManager/customer/{customer_oid}",
    response_model=TicketListResponse,
    summary="Fetch all support tickets for a customer",
)
def get_tickets_for_customer(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    customer_oid: str,
) -> TicketListResponse:
    tickets = ticket_manager.find_by(customer_oid=customer_oid)

    return TicketListResponse(
        tickets=[SupportTicketResponse(**ticket.json_repr()) for ticket in tickets]
    )


@router.get(
    "/service/TicketManager/owner/{owner_oid}",
    response_model=TicketListResponse,
    summary="Fetch all support tickets for an owner",
)
def get_tickets_for_owner(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    owner_oid: str,
) -> TicketListResponse:
    tickets = ticket_manager.find_by(owner_oid=owner_oid)

    return TicketListResponse(
        tickets=[SupportTicketResponse(**ticket.json_repr()) for ticket in tickets]
    )


@router.get(
    "/service/TicketManager/project/{project_oid}",
    response_model=TicketListResponse,
    summary="Fetch all support tickets for a project",
)
def get_tickets_for_project(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    project_oid: str,
) -> TicketListResponse:
    tickets = ticket_manager.find_by(project_oid=project_oid)

    return TicketListResponse(
        tickets=[SupportTicketResponse(**ticket.json_repr()) for ticket in tickets]
    )


@router.post(
    "/service/TicketManager/message/new",
    response_model=Response,
    summary="Create a new support ticket message",
)
def create_message(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    payload: SupportTicketMessagePayload,
) -> Response:
    return Response(result=ticket_manager.add_message(convert_message_payload(payload)))


@router.post(
    "/service/TicketManager/message/{message_oid}",
    response_model=Response,
    summary="Update an existing support ticket message",
)
def update_message(
    message_oid: str,
    payload: SupportTicketMessagePayload,
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
) -> Response:
    existing_message = ticket_manager.find_message(message_oid)
    if existing_message is None:
        raise HTTPException(status_code=404, detail="Support ticket message not found")

    return Response(
        result=ticket_manager.update_message(
            existing_message, convert_message_payload(payload)
        )
    )


@router.post(
    "/service/TicketManager/message/{message_oid}/attachment",
    response_model=Response,
    summary="Upload or replace a support ticket message attachment",
)
def upload_message_attachment(
    message_oid: str,
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    file: Annotated[
        UploadFile,
        File(description="Attachment file. Maximum size is 25 MB."),
    ],
) -> Response:
    existing_message = ticket_manager.find_message(message_oid)
    if existing_message is None:
        raise HTTPException(status_code=404, detail="Support ticket message not found")

    return Response(result=ticket_manager.attach(existing_message, file))


@router.get(
    "/service/TicketManager/ticket/{ticket_oid}",
    response_model=TicketWithMessagesResponse,
    summary="Fetch one support ticket with all related messages",
)
def get_ticket_with_messages(
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    ticket_oid: str,
) -> TicketWithMessagesResponse:
    ticket = ticket_manager.find(ticket_oid)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Support ticket not found")

    messages = ticket_manager.find_messages_by(ticket_oid=ticket_oid)

    return TicketWithMessagesResponse(
        ticket=SupportTicketResponse(**ticket.json_repr()),
        messages=[
            SupportTicketMessageResponse(**message.json_repr()) for message in messages
        ],
    )


@router.post(
    "/service/Andromeda/tickets/new",
    response_model=AndromedaTicketCreateResponse,
    summary="Create a new Andromeda support ticket with an initial message",
)
def create_andromeda_ticket(
    request: Request,
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    payload: AndromedaTicketPayload,
) -> AndromedaTicketCreateResponse:
    user = get_user_from_headers(request.headers, throw=True)
    ticket = SupportTicket(
        title=payload.subject,
        state=SupportTicketState.NEW,
        customer_oid=str(user.db_id),
        project_oid=payload.project_oid,
        compute_project_id=payload.compute_project_id,
        service_oids=payload.service_oids,
        job_id=payload.job_id,
    )
    if not ticket_manager.add(ticket):
        return AndromedaTicketCreateResponse(result=False, message_oid=None)

    message = SupportTicketMessage(
        ticket_oid=str(ticket.db_id),
        subject=payload.subject,
        body=payload.body,
        message_type=SupportTicketMessageType.INCOMING,
        created=datetime.now(tz=timezone.utc),
    )
    if ticket_manager.add_message(message):
        return AndromedaTicketCreateResponse(
            result=True,
            message_oid=str(message.db_id),
        )

    db_manager = DatabaseManager()
    db_manager.delete_item(ticket)

    return AndromedaTicketCreateResponse(result=False, message_oid=None)


@router.post(
    "/service/Andromeda/tickets/message/{message_oid}/attachment",
    response_model=Response,
    summary="Upload or replace an attachment for an Andromeda support ticket message",
)
def create_andromeda_ticket_message_attachment(
    request: Request,
    message_oid: str,
    ticket_manager: Annotated[TicketManager, Depends(get_ticket_manager)],
    file: Annotated[
        UploadFile,
        File(description="Attachment file. Maximum size is 25 MB."),
    ],
) -> Response:
    user = get_user_from_headers(request.headers, throw=True)

    existing_message = ticket_manager.find_message(message_oid)
    if existing_message is None:
        raise HTTPException(status_code=404, detail="Support ticket message not found")

    ticket = ticket_manager.find(existing_message.ticket_oid)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Support ticket not found")
    if ticket.customer_oid != str(user.db_id):
        raise HTTPException(status_code=403, detail="Forbidden")

    return Response(result=ticket_manager.attach(existing_message, file))
