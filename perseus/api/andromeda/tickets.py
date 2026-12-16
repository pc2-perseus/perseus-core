from datetime import datetime, timezone
from typing import Annotated

from dependency_injector.wiring import inject, Provide
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from perseus.container import Container
from perseus.datamanager import (
    DatabaseManager,
    SupportTicket,
    SupportTicketMessage,
    SupportTicketMessageType,
    SupportTicketState,
)
from perseus.model.tickets import (
    AndromedaTicketCreateResponse,
    AndromedaTicketPayload,
    Response,
)
from perseus.security import get_user_from_headers
from perseus.services.TicketManager import TicketManager

router: APIRouter = APIRouter(tags=["Andromeda"], prefix="/tickets")


@router.post(
    "/new",
    response_model=AndromedaTicketCreateResponse,
    summary="Create a new Andromeda support ticket with an initial message",
)
@inject
def create(
    request: Request,
    ticket_manager: Annotated[
        TicketManager, Depends(Provide[Container.ticket_manager])
    ],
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
    "/message/{message_oid}/attachment",
    response_model=Response,
    summary="Upload or replace an attachment for an Andromeda support ticket message",
)
@inject
def create_message_attachment(
    request: Request,
    message_oid: str,
    ticket_manager: Annotated[
        TicketManager, Depends(Provide[Container.ticket_manager])
    ],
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
