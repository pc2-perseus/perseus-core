import os
from abc import ABC, abstractmethod
from typing import IO

from fastapi import HTTPException, status
from starlette.datastructures import UploadFile

from perseus.datamanager import (
    DatabaseManager,
    Person,
    Project,
    SupportTicket,
    SupportTicketMessage,
    SystemStatusService,
)
from perseus.security import CoreRoleName


class NamedFile:
    def __init__(self, file: IO, name: str):
        self.file = file
        self.name = name

    def read(self, *args, **kwargs):
        return self.file.read(*args, **kwargs)

    def seek(self, *args, **kwargs):
        return self.file.seek(*args, **kwargs)

    def tell(self):
        return self.file.tell()


class TicketManager(ABC):
    @abstractmethod
    def add(self, ticket: SupportTicket) -> bool:
        pass

    @abstractmethod
    def update(self, existing_ticket: SupportTicket, new_ticket: SupportTicket) -> bool:
        pass

    @abstractmethod
    def find(self, oid: str) -> SupportTicket | None:
        pass

    @abstractmethod
    def find_by(
        self,
        *,
        customer_oid: str | None = None,
        owner_oid: str | None = None,
        project_oid: str | None = None,
    ) -> list[SupportTicket]:
        pass

    @abstractmethod
    def add_message(self, message: SupportTicketMessage) -> bool:
        pass

    @abstractmethod
    def update_message(
        self,
        existing_message: SupportTicketMessage,
        new_message: SupportTicketMessage,
    ) -> bool:
        pass

    @abstractmethod
    def attach(self, message: SupportTicketMessage, file: IO | None) -> bool:
        pass

    @abstractmethod
    def find_message(self, oid: str) -> SupportTicketMessage | None:
        pass

    @abstractmethod
    def find_messages_by(self, *, ticket_oid: str) -> list[SupportTicketMessage]:
        pass

    @classmethod
    def roles(cls) -> list[CoreRoleName]:
        return [
            CoreRoleName.OWNER,
            CoreRoleName.SUPPORT_L1,
            CoreRoleName.SUPPORT_L2,
            CoreRoleName.SUPPORT_L3,
            CoreRoleName.SCIENTIFIC_SUPPORT,
        ]


class DatabaseTicketManager(TicketManager):
    MAX_ATTACHMENT_SIZE = 25 * 1024 * 1024

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def add(self, ticket: SupportTicket) -> bool:
        self._validate_ticket_relations(ticket)

        return self.db_manager.add_item(ticket) is not None

    def update(self, existing_ticket: SupportTicket, new_ticket: SupportTicket) -> bool:
        self._validate_ticket_relations(new_ticket)

        existing_ticket.title = new_ticket.title
        existing_ticket.state = new_ticket.state
        existing_ticket.customer_oid = new_ticket.customer_oid
        existing_ticket.owner_oid = new_ticket.owner_oid
        existing_ticket.queue = new_ticket.queue
        existing_ticket.project_oid = new_ticket.project_oid
        existing_ticket.compute_project_id = new_ticket.compute_project_id
        existing_ticket.service_oids = new_ticket.service_oids
        existing_ticket.job_id = new_ticket.job_id
        existing_ticket.reminder = new_ticket.reminder
        existing_ticket.merged_into_ticket_oid = new_ticket.merged_into_ticket_oid

        return self.db_manager.add_item(existing_ticket) is not None

    def find(self, oid: str) -> SupportTicket | None:
        return self.db_manager.get_item(SupportTicket, oid=oid)

    def find_by(
        self,
        customer_oid: str | None = None,
        owner_oid: str | None = None,
        project_oid: str | None = None,
    ) -> list[SupportTicket]:
        search_filter: dict[str, str] = {}

        if customer_oid is not None:
            self._validate_person(customer_oid, "Customer not found")
            search_filter["customer_oid"] = customer_oid
        elif owner_oid is not None:
            self._validate_person(owner_oid, "Owner not found")
            search_filter["owner_oid"] = owner_oid
        elif project_oid is not None:
            self._validate_project(project_oid)
            search_filter["project_oid"] = project_oid

        tickets = self.db_manager.get_items(
            SupportTicket,
            search_filter=search_filter,
            sort_by={"_id": -1},
        )

        return [] if tickets is None else tickets

    def add_message(self, message: SupportTicketMessage) -> bool:
        self._validate_message_relations(message)
        return self.db_manager.add_item(message) is not None

    def update_message(
        self,
        existing_message: SupportTicketMessage,
        new_message: SupportTicketMessage,
    ) -> bool:
        self._validate_message_relations(new_message)

        existing_message.ticket_oid = new_message.ticket_oid
        existing_message.subject = new_message.subject
        existing_message.body = new_message.body
        existing_message.message_type = new_message.message_type
        existing_message.created = new_message.created

        if self.db_manager.add_item(existing_message) is None:
            return False

        return True

    def attach(self, message: SupportTicketMessage, file: IO | None) -> bool:
        if file is None:
            raise HTTPException(status_code=400, detail="Attachment file is required")

        if not isinstance(file, UploadFile):
            raise HTTPException(status_code=400, detail="Invalid attachment upload")

        prepared_file = file.file
        self._validate_attachment_size(prepared_file)

        if prepared_file is None:
            return False

        identifier = os.path.basename(file.filename or "")
        if identifier == "":
            raise HTTPException(status_code=400, detail="Invalid attachment filename")

        named_file = NamedFile(prepared_file, identifier)
        prepared_file.seek(0)

        return (
            self.db_manager.add_associated_file(
                item=message,
                file=named_file,
                identifier=identifier,
                tags="attachment",
            )
            is not None
        )

    def find_message(self, oid: str) -> SupportTicketMessage | None:
        return self.db_manager.get_item(SupportTicketMessage, oid=oid)

    def find_messages_by(self, ticket_oid: str) -> list[SupportTicketMessage]:
        if self.find(ticket_oid) is None:
            raise HTTPException(status_code=404, detail="Support ticket not found")

        messages = self.db_manager.get_items(
            SupportTicketMessage,
            search_filter={"ticket_oid": ticket_oid},
            sort_by={"created": 1, "_id": 1},
        )

        return [] if messages is None else messages

    def _validate_person(self, person_oid: str | None, detail: str):
        if person_oid is None:
            return None

        if person_oid == "":
            raise HTTPException(status_code=400, detail="Person OID cannot be empty")

        person = self.db_manager.get_item(Person, oid=person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail=detail)

        return person

    def _validate_project(self, project_oid: str | None) -> Project | None:
        if project_oid is None:
            return None

        project = self.db_manager.get_item(Project, oid=project_oid)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        return project

    def _validate_compute_project(
        self, project: Project | None, compute_project_id: str | None
    ):
        if compute_project_id is None:
            return
        if project is None:
            raise HTTPException(
                status_code=400,
                detail="project_oid is required when compute_project_id is set",
            )
        if not any(
            compute_project.compute_project_id == compute_project_id
            for compute_project in project.compute_projects
        ):
            raise HTTPException(status_code=404, detail="Compute project not found")

    def _validate_service_oids(self, service_oids: list[str]):
        for service_oid in service_oids:
            system_status_service = self.db_manager.get_item(
                SystemStatusService, oid=service_oid
            )
            if system_status_service is None:
                raise HTTPException(
                    status_code=404, detail="System status service not found"
                )

    def _validate_merged_ticket_oid(self, merged_into_ticket_oid: str | None):
        if merged_into_ticket_oid is None:
            return
        merged_ticket = self.db_manager.get_item(
            SupportTicket, oid=merged_into_ticket_oid
        )
        if merged_ticket is None:
            raise HTTPException(status_code=404, detail="Merged ticket not found")

    def _validate_ticket_relations(self, ticket: SupportTicket):
        self._validate_person(ticket.customer_oid, "Customer not found")
        self._validate_person(ticket.owner_oid, "Owner not found")
        project = self._validate_project(ticket.project_oid)
        self._validate_compute_project(project, ticket.compute_project_id)
        self._validate_service_oids(ticket.service_oids)
        self._validate_merged_ticket_oid(ticket.merged_into_ticket_oid)

    def _validate_message_relations(self, message: SupportTicketMessage):
        ticket = self.db_manager.get_item(SupportTicket, oid=message.ticket_oid)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Support ticket not found")

    def _validate_attachment_size(self, file_obj: IO):
        current_position = file_obj.tell()
        file_obj.seek(0, os.SEEK_END)
        size = file_obj.tell()
        file_obj.seek(current_position)
        if size > self.MAX_ATTACHMENT_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Attachment exceeds 25MB limit",
            )
