from uuid import uuid4

from perseus.datamanager import (
    DatabaseManager,
    Project,
    EmailTemplate,
    EmailTemplateType,
    Person,
)
from perseus.security import CoreRoleName
from perseus.state_machine import StateMachine, Path, Event, Choice
from perseus.states.BaseState import BaseState
from perseus.config import ANDROMEDA_URL


class Andromeda(BaseState):
    @classmethod
    def initialize(cls):
        Andromeda.add_permission(CoreRoleName.OWNER)

    @classmethod
    def get_tasks(cls, **kwargs) -> list:
        return []

    @classmethod
    def handle_action(cls, project, task_id: str, content: dict):
        return

    @classmethod
    def get_internal_state_machine(cls, project: Project | None = None) -> StateMachine:
        # if the PI submitted the proposal, the PC must claim its position
        pi_submitted = Path(
            ("PI_SUBMITTED", ["PI"]),
            ("SUBMITTED", None),
        )

        # if the PC submitted the proposal, the PI must claim its position and submit the proposal
        pc_submitted = Path(
            ("PC_SUBMITTED", ["PC"]),
            ("SUBMITTED", None),
        )

        # if the submitting person is both PI and PC, the proposal is submitted. Nothing has to be claimed
        pc_and_pi_submitted = Path(("SUBMITTED", ["PI_PC"]))

        choice = Choice(pi_submitted, pc_submitted, pc_and_pi_submitted)

        internal_state_machine_path = Path(
            # the project is in state CREATED when it was saved, but not yet submitted
            ("CREATED", None),
            (choice, None),
        )

        return StateMachine(internal_state_machine_path)

    @classmethod
    def claim_principal_investigator(
        cls, project: Project, principal_investigator: Person, token: str
    ) -> bool:
        if (
            "pi_claim_token" in project.custom_fields
            and project.custom_fields["pi_claim_token"] == token
        ):
            db_manager = DatabaseManager()
            project.principal_investigator_id = str(principal_investigator.db_id)
            del project.custom_fields["pi_claim_token"]
            return db_manager.add_item(project) is not None
        return False

    @classmethod
    def claim_person_of_contact(
        cls, project: Project, person_of_contact: Person, token: str
    ) -> bool:
        if (
            "pc_claim_token" in project.custom_fields
            and project.custom_fields["pc_claim_token"] == token
            and Andromeda.get_current_internal_states(project) == ["PI_SUBMITTED"]
        ):
            db_manager = DatabaseManager()
            project.person_of_contact_id = str(person_of_contact.db_id)
            del project.custom_fields["pc_claim_token"]
            db_manager.add_item(project)

            # Send a confirmation email before transitioning to SUBMITTED state
            Andromeda._send_submission_confirmation_email(project)

            return Andromeda.trigger_event(
                project, value="SUBMITTED", comment="PC was claimed", by="PC"
            )
        return False

    @classmethod
    def submit_as_person_of_contact(cls, project: Project) -> bool:
        project_oids = [str(p.db_id) for p in Andromeda.get_state_projects()]
        # PC is set, but PI is not. Send email to PI to claim role
        if (
            "pi_email" in project.custom_fields
            and str(project.db_id) in project_oids
            and Andromeda.get_current_internal_states(project) == ["CREATED"]
        ):
            db_manager = DatabaseManager()

            project.custom_fields["pi_claim_token"] = str(uuid4())
            db_manager.add_item(project)

            email_template = cls._get_or_create_email_template(
                template_id="Andromeda-PI-claim",
                name=f"Verify your role for HPC proposal {project.abbreviation}",
                default_content=(
                    "This is an automatically generated email. Please do not reply to this message.<br /><br />"
                    "{pc.firstname} {pc.lastname} created a new HPC proposal of type '{project.project_type}' with the title {project.title}.<br /><br />"
                    "They request you to submit the proposal as principal investigator (PI). To do so, please follow the link below:<br /><br />"
                    f"{f"<a href='{ANDROMEDA_URL}/compute-proposal/{str(project.db_id)}/claim-pi?token={project.custom_fields['pi_claim_token']}'>{ANDROMEDA_URL}/compute-proposal/{str(project.db_id)}/claim-pi?token={project.custom_fields['pi_claim_token']}</a>" if ANDROMEDA_URL is not None else 'An error occurred while generating the link. Please reach out to us.'}<br /><br />"
                    "It is possible that another person specified your email address by mistake. In this case, please ignore this message."
                ),
            )

            email_template.format_email_template(project).send(
                project.custom_fields["pi_email"], email_template.name
            )

            Andromeda.trigger_event(
                project,
                value=None,
                comment="PC finalized proposal, waiting for PI to claim role and submit",
                by="PC",
            )

            project = db_manager.get_item(Project, oid=project.db_id)
            if project is None:
                return False

            return Andromeda.trigger_internal_event(
                project, Event(state_id="CREATED", value="PC")
            )
        return False

    @classmethod
    def submit_as_principal_investigator(cls, project: Project) -> bool:
        project_oids = [str(p.db_id) for p in Andromeda.get_state_projects()]
        if str(project.db_id) in project_oids:
            db_manager = DatabaseManager()

            # PI and PC is set, project can be submitted
            if (
                project.principal_investigator_id is not None
                and project.person_of_contact_id is not None
            ):
                if Andromeda.get_current_internal_states(project) == ["CREATED"]:
                    if not Andromeda.trigger_internal_event(
                        project, Event(state_id="CREATED", value="PI_PC")
                    ):
                        return False

                # Send a confirmation email before transitioning to SUBMITTED state
                Andromeda._send_submission_confirmation_email(project)

                return Andromeda.trigger_event(
                    project,
                    value="SUBMITTED",
                    comment="PI submitted successfully",
                    by="PI",
                )

            # PI is set, PC is not. Send email to PC to claim role
            if (
                project.principal_investigator_id != project.person_of_contact_id
                and "pc_email" in project.custom_fields
            ):
                project.custom_fields["pc_claim_token"] = str(uuid4())
                db_manager.add_item(project)

                email_template = cls._get_or_create_email_template(
                    template_id="Andromeda-PC-claim",
                    name=f"Verify your role for HPC proposal {project.abbreviation}",
                    default_content=(
                        "This is an automatically generated email. Please do not reply to this message.<br /><br />"
                        "{pi.firstname} {pi.lastname} submitted a new HPC proposal of type '{project.project_type}' with the title {project.title}.<br /><br />"
                        "They request you to confirm your role as person of contact (PC). To do so, please follow the link below:<br /><br />"
                        f"{f"<a href='{ANDROMEDA_URL}/compute-proposal/{str(project.db_id)}/claim-pc?token={project.custom_fields['pc_claim_token']}'>{ANDROMEDA_URL}/compute-proposal/{str(project.db_id)}/claim-pc?token={project.custom_fields['pc_claim_token']}</a>" if ANDROMEDA_URL is not None else 'An error occurred while generating the link. Please reach out to us.'}<br /><br />"
                        "It is possible that another person specified your email address by mistake. In this case, please ignore this message."
                    ),
                )

                email_template.format_email_template(project).send(
                    project.custom_fields["pc_email"], email_template.name
                )

                Andromeda.trigger_event(
                    project,
                    value=None,
                    comment="PI submitted, waiting for PC to claim role",
                    by="PI",
                )

                project = db_manager.get_item(Project, oid=project.db_id)
                if project is None:
                    return False

                return Andromeda.trigger_internal_event(
                    project, Event(state_id="CREATED", value="PI")
                )

        return False

    @classmethod
    def _get_or_create_email_template(
        cls, template_id: str, name: str, default_content: str
    ) -> EmailTemplate:
        db_manager = DatabaseManager()
        email_template = db_manager.get_item(
            EmailTemplate,
            search_filter={
                "template_id": template_id,
                "email_template_type": EmailTemplateType.EXTERNAL.value,
            },
        )

        if email_template is None:
            email_template = EmailTemplate(
                template_id=template_id,
                name=name,
                email_template_type=EmailTemplateType.EXTERNAL,
                content=default_content,
            )
        return email_template

    @classmethod
    def _send_submission_confirmation_email(cls, project: Project):
        """
        Sends a confirmation email to both PI and PC when a proposal is successfully submitted.
        This notifies them that the proposal is complete and now being processed.
        """
        email_template = cls._get_or_create_email_template(
            template_id="Andromeda-submission-confirmation",
            name=f"HPC proposal {project.abbreviation} successfully submitted",
            default_content=(
                "{greeting}<br><br>"
                "your HPC proposal <b>'{project.title}'</b> ({project.abbreviation}) has been successfully submitted.<br><br>"
                "All required data is complete and both the Principal Investigator and Person of Contact have given their consent.<br><br>"
                "Overview of the proposal:<br><br>"
                "{project.title} ({project.abbreviation}) - type {project.project_type} project with the following duration:<br>"
                "{project.description}<br><br>"
                "Start: {start}<br>"
                "End: {end}<br><br>"
                "The requested resources are:<br>"
                "{requested_resource_list}<br><br>"
                "Your proposal is now being processed and reviewed.<br><br>"
                "We will contact you once the review is complete.<br><br>"
                "Best regards,<br>"
                "PERSEUS"
            ),
        )

        Andromeda.send_external_email_template(
            project,
            include_principal_investigator=True,
            include_person_of_contact=True,
            template=email_template,
        )
