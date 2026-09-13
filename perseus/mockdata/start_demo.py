import time
from os import getenv

from perseus.datamanager import (
    DatabaseManager,
    Person,
    Resource,
    Cluster,
    Project,
    Organization,
    Institute,
    Limit,
    ResourceUsage,
    ResourcePriority,
    EmailTemplate,
    Job,
    AndromedaConfiguration,
    SupportTicket,
    SupportTicketMessage,
    Notification,
    UserInvitation,
    SSHKey,
)

from .mock_affiliations import mock_affiliations
from .mock_persons import mock_persons
from .mock_resources import mock_resources
from .mock_projects import mock_projects
from .mock_priorities import mock_priorities
from .mock_email_templates import mock_email_templates
from .mock_andromeda_config import mock_andromeda_config
from .mock_support_tickets import mock_support_tickets
from .mock_notifications import mock_notifications
from .mock_user_invitations import mock_user_invitations
from .mock_ssh_keys import mock_ssh_keys
from perseus.logger import development_logger, production_logger
from perseus.config import DEMO_REDUCED_MOCK_DATA


def start_demo():

    # check if the database name is set as an environment variable
    if getenv("MONGODB_DATABASE_NAME") is None:
        production_logger.critical(
            "You want to start the DEMO mode but no database name is explicitly set. The DEMO mode wipes your whole database. So handle with care and set a database name as an environment variable. Exiting now."
        )
        exit(1)

    db_manager = DatabaseManager()

    if DEMO_REDUCED_MOCK_DATA:
        development_logger.info("Starting mock data generation in reduced mode.")
    else:
        development_logger.info("Starting mock data generation. This may take a while.")

    start_time = time.time()

    # mock resources
    all_clusters = db_manager.get_items(Cluster)
    if all_clusters is not None:
        for cluster in all_clusters:
            db_manager.delete_item(cluster)
    all_resources = db_manager.get_items(Resource)
    if all_resources is not None:
        for resource in all_resources:
            db_manager.delete_item(resource)
    all_limits = db_manager.get_items(Limit)
    if all_limits is not None:
        for limit in all_limits:
            db_manager.delete_item(limit)
    mock_resources()

    # mock persons
    all_person = db_manager.get_items(Person)
    if all_person is not None:
        for person in all_person:
            db_manager.delete_item(person)
    mock_persons()

    # mock SSH keys
    all_ssh_keys = db_manager.get_items(SSHKey)
    if all_ssh_keys is not None:
        for ssh_key in all_ssh_keys:
            db_manager.delete_item(ssh_key)

    mock_ssh_keys()

    # mock affiliations
    all_organizations = db_manager.get_items(Organization)
    if all_organizations is not None:
        for organization in all_organizations:
            db_manager.delete_item(organization)
    all_institutes = db_manager.get_items(Institute)
    if all_institutes is not None:
        for institute in all_institutes:
            db_manager.delete_item(institute)
    mock_affiliations()

    # mock priorities
    all_priorities = db_manager.get_items(ResourcePriority)
    if all_priorities is not None:
        for priority in all_priorities:
            db_manager.delete_item(priority)
    mock_priorities()

    # mock email templates
    all_email_templates = db_manager.get_items(EmailTemplate)
    if all_email_templates is not None:
        for email_template in all_email_templates:
            db_manager.delete_item(email_template)
    mock_email_templates()

    # mock projects
    all_projects = db_manager.get_items(Project)
    if all_projects is not None:
        for project in all_projects:
            db_manager.delete_item(project)
    all_usage_elements = db_manager.get_items(ResourceUsage)
    if all_usage_elements is not None:
        for usage_element in all_usage_elements:
            db_manager.delete_item(usage_element)
    all_jobs = db_manager.get_items(Job)
    if all_jobs is not None:
        for job in all_jobs:
            db_manager.delete_item(job)
    mock_projects()

    # mock user invitations
    all_user_invitations = db_manager.get_items(UserInvitation)
    if all_user_invitations is not None:
        for user_invitation in all_user_invitations:
            db_manager.delete_item(user_invitation)

    mock_user_invitations()

    # mock support tickets
    all_support_ticket_messages = db_manager.get_items(SupportTicketMessage)
    if all_support_ticket_messages is not None:
        for support_ticket_message in all_support_ticket_messages:
            db_manager.delete_item(support_ticket_message)

    all_support_tickets = db_manager.get_items(SupportTicket)
    if all_support_tickets is not None:
        for support_ticket in all_support_tickets:
            db_manager.delete_item(support_ticket)

    mock_support_tickets()

    # mock notifications
    all_notifications = db_manager.get_items(Notification)
    if all_notifications is not None:
        for notification in all_notifications:
            db_manager.delete_item(notification)

    mock_notifications()

    # mock andromeda config
    all_andromeda_configs = db_manager.get_items(AndromedaConfiguration)
    if all_andromeda_configs is not None:
        for andromeda_config in all_andromeda_configs:
            db_manager.delete_item(andromeda_config)
    mock_andromeda_config()

    development_logger.info(
        f"Finished mock data generation in {time.time() - start_time:.2f} seconds."
    )
