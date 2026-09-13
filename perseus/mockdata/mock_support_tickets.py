from datetime import datetime, timedelta, timezone

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import (
    DatabaseManager,
    Person,
    Project,
    SupportTicket,
    SupportTicketMessage,
)
from perseus.datamanager.SupportTicket import SupportTicketState
from perseus.datamanager.SupportTicketMessage import SupportTicketMessageType


def mock_support_tickets():
    db_manager = DatabaseManager()

    all_persons = (
        db_manager.get_items(
            Person,
            size=2,
        )
        or []
    )

    all_projects = (
        db_manager.get_items(
            Project,
            size=1,
        )
        or []
    )

    if not all_persons:
        return

    now = datetime.now(tz=timezone.utc)

    customer = all_persons[0]
    owner = all_persons[1] if len(all_persons) > 1 else None
    project = all_projects[0] if all_projects else None

    tickets = [
        SupportTicket(
            title="Unable to access compute project",
            state=SupportTicketState.NEW,
            customer_oid=str(customer.db_id),
            project_oid=str(project.db_id) if project is not None else None,
        ),
        SupportTicket(
            title="Job remains queued",
            state=SupportTicketState.OPEN,
            customer_oid=str(customer.db_id),
            owner_oid=str(owner.db_id) if owner is not None else None,
            project_oid=str(project.db_id) if project is not None else None,
        ),
        SupportTicket(
            title="Storage quota question",
            state=SupportTicketState.CLOSED_SUCCESS,
            customer_oid=str(customer.db_id),
            owner_oid=str(owner.db_id) if owner is not None else None,
            project_oid=str(project.db_id) if project is not None else None,
        ),
        SupportTicket(
            title="Follow up on resource request",
            state=SupportTicketState.REMINDER,
            customer_oid=str(customer.db_id),
            owner_oid=str(owner.db_id) if owner is not None else None,
            project_oid=str(project.db_id) if project is not None else None,
            reminder=now + timedelta(days=7),
        ),
    ]

    if DEMO_REDUCED_MOCK_DATA:
        tickets = tickets[:2]

    for index, ticket in enumerate(tickets):
        ticket_oid = db_manager.add_item(ticket)

        if ticket_oid is None:
            continue

        db_manager.add_item(
            SupportTicketMessage(
                ticket_oid=str(ticket_oid),
                subject=ticket.title,
                body=(
                    "This is a sample support ticket message for the demo environment."
                ),
                message_type=(
                    SupportTicketMessageType.INCOMING
                    if index == 0
                    else SupportTicketMessageType.OUTGOING_MANUAL
                ),
                created=now - timedelta(days=index),
            )
        )
