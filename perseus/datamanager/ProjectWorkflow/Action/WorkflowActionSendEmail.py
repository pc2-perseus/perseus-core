from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal
from dependency_injector.providers import Provider
from dependency_injector.wiring import Provide, inject

from perseus.datamanager import DatabaseManager, Person, Project
from perseus.datamanager.ProjectWorkflow import Workflow
from perseus.datamanager.ProjectWorkflow.Action import (
    WorkflowAction,
    WorkflowActionPayload,
    WorkflowActionResponse,
)
from perseus.utils import send_html_template_mail

if TYPE_CHECKING:
    from perseus.services.email_formatter import EmailFormatter


@dataclass(kw_only=True)
class WorkflowActionSendEmail(WorkflowAction):
    TYPE: ClassVar[str] = "send_email"

    recipient: Literal["PI", "PC"] | Person | str
    subject: str
    content: str
    cta_button_text: str | None = None
    cta_button_url: str | None = None

    @inject
    def run(
        self,
        project: Project,
        workflow: Workflow,
        email_formatter: Provider[EmailFormatter] = Provide["email_formatter.provider"],
    ):
        formatter = email_formatter(project)

        parsed_subject = formatter.format(self.subject) or self.subject
        parsed_content = formatter.format(self.content) or self.content
        parsed_cta_button_text = formatter.format(self.cta_button_text)
        parsed_cta_button_url = formatter.format(self.cta_button_url)

        recipient = self._resolve_recipient(project)

        send_html_template_mail(
            to=recipient,
            subject=parsed_subject,
            content=parsed_content,
            cta_button_text=parsed_cta_button_text,
            cta_button_url=parsed_cta_button_url,
            raise_on_error=True,
        )

    def _resolve_recipient(self, project: Project) -> Person | str:
        if self.recipient == "PI":
            db_manager = DatabaseManager()
            pi = db_manager.get_item(Person, oid=project.principal_investigator_id)
            if pi is None:
                raise ValueError("Principal investigator not found")
            return pi

        if self.recipient == "PC":
            db_manager = DatabaseManager()
            pc = db_manager.get_item(Person, oid=project.person_of_contact_id)
            if pc is None:
                raise ValueError("Person of contact not found")
            return pc

        return self.recipient

    def get_response(self) -> WorkflowActionSendEmailResponse:
        recipient = (
            self.recipient.email
            if isinstance(self.recipient, Person)
            else self.recipient
        )

        return WorkflowActionSendEmailResponse(
            id=self._id.__str__(),
            recipient=recipient,
            subject=self.subject,
            content=self.content,
            cta_button_text=self.cta_button_text,
            cta_button_url=self.cta_button_url,
        )

    @classmethod
    def validate_payload(cls, payload: dict) -> list[str]:
        errors = []
        for field_name in ("recipient", "subject", "content"):
            if not payload[field_name].strip():
                errors.append(f"Workflow action field '{field_name}' must not be blank")
        return errors


class WorkflowActionSendEmailPayload(WorkflowActionPayload):
    type: Literal["send_email"] = "send_email"
    recipient: str
    subject: str
    content: str
    cta_button_text: str | None = None
    cta_button_url: str | None = None


class WorkflowActionSendEmailResponse(
    WorkflowActionSendEmailPayload, WorkflowActionResponse
):
    pass
