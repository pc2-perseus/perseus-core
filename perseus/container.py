from dependency_injector.containers import DeclarativeContainer, WiringConfiguration
from dependency_injector.providers import Factory, Configuration, Provider, Singleton

from perseus.datamanager import DatabaseManager
from perseus.services.account_requests import (
    AccountRequestManager,
    DatabaseAccountRequestManager,
)
from perseus.services.Andromeda.account_requests import (
    AccountRequestSubmissionManager,
    DatabaseAccountRequestSubmissionManager,
)
from perseus.datamanager.ProjectWorkflow import ConditionContext
from perseus.services.email_formatter import EmailFormatter, EmailPlaceholderFormatter
from perseus.services.TicketManager import DatabaseTicketManager, TicketManager
from perseus.services.project_search import (
    DatabaseProjectSearchManager,
    ProjectSearchManager,
)
from perseus.services.security import AccessControl, DatabaseAccessControl
from perseus.services.service_catalog import (
    ServiceCatalogItemManager,
    DatabaseServiceCatalogItemManager,
    ServiceCatalogAvailableItemManager,
    DatabaseServiceCatalogAvailableItemManager,
    ServiceCatalogRequestManager,
    DatabaseServiceCatalogRequestManager,
)
from perseus.services.project_workflow.engine.engine import WorkflowEngine
from perseus.services.project_workflow.engine.listener import WorkflowEventListener
from perseus.services.project_workflow.workflow.database import DatabaseWorkflowProvider
from perseus.services.project_workflow.workflow.base import WorkflowProvider
from perseus.services.project_workflow.subscription.database import (
    DatabaseWorkflowSubscriptionProvider,
)
from perseus.services.project_workflow.subscription.base import (
    WorkflowSubscriptionProvider,
)
from perseus.services.project_workflow.execution.database import (
    DatabaseWorkflowExecutionProvider,
)
from perseus.services.project_workflow.execution.base import WorkflowExecutionProvider


class Container(DeclarativeContainer):
    config = Configuration()
    wiring_config = WiringConfiguration(
        packages=[".api", ".datamanager.ProjectWorkflow"],
        modules=[".datamanager.EmailTemplate"],
    )

    # ------------------ SERVICES ------------------ #
    db_manager = Factory(DatabaseManager)
    account_request_manager: Provider[AccountRequestManager] = Factory(
        DatabaseAccountRequestManager, db_manager=db_manager
    )
    account_request_submission_manager: Provider[AccountRequestSubmissionManager] = (
        Factory(DatabaseAccountRequestSubmissionManager, db_manager=db_manager)
    )
    access_control: Provider[AccessControl] = Factory(DatabaseAccessControl)

    project_search_manager: Provider[ProjectSearchManager] = Factory(
        DatabaseProjectSearchManager, db_manager=db_manager
    )
    ticket_manager: Provider[TicketManager] = Factory(
        DatabaseTicketManager, db_manager=db_manager
    )
    workflow_provider: Provider[WorkflowProvider] = Factory(
        DatabaseWorkflowProvider, db_manager=db_manager
    )
    subscription_provider: Provider[WorkflowSubscriptionProvider] = Factory(
        DatabaseWorkflowSubscriptionProvider, db_manager=db_manager
    )
    execution_provider: Provider[WorkflowExecutionProvider] = Factory(
        DatabaseWorkflowExecutionProvider, db_manager=db_manager
    )

    # Singletons: the listener connects live Blinker signal handlers as a
    # side effect of construction, and the engine wraps that same listener -
    # constructing either more than once per process would connect duplicate
    # handlers and record every event twice.
    workflow_event_listener: Provider[WorkflowEventListener] = Singleton(
        WorkflowEventListener, db_manager=db_manager
    )
    workflow_engine: Provider[WorkflowEngine] = Singleton(
        WorkflowEngine,
        db_manager=db_manager,
        workflow_provider=workflow_provider,
        subscription_provider=subscription_provider,
        execution_provider=execution_provider,
        listener=workflow_event_listener,
    )

    email_formatter: Provider[EmailFormatter] = Factory(EmailPlaceholderFormatter)

    # The remaining arguments (project, now) are supplied by the caller:
    # container.condition_context(project=project).
    condition_context: Provider[ConditionContext] = Factory(
        ConditionContext, db_manager=db_manager
    )
    service_catalog_item_manager: Provider[ServiceCatalogItemManager] = Factory(
        DatabaseServiceCatalogItemManager,
        db_manager=db_manager,
    )
    service_catalog_available_item_manager: Provider[
        ServiceCatalogAvailableItemManager
    ] = Factory(
        DatabaseServiceCatalogAvailableItemManager,
        db_manager=db_manager,
    )
    service_catalog_item_request_manager: Provider[ServiceCatalogRequestManager] = (
        Factory(
            DatabaseServiceCatalogRequestManager,
            db_manager=db_manager,
            access_control=access_control,
            item_manager=service_catalog_item_manager,
            available_item_manager=service_catalog_available_item_manager,
        )
    )
