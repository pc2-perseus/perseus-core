from .account_requests import (
    initialize_permissions as initialize_account_requests_permissions,
)
from .account_requests import router as account_requests_router
from .andromeda import (
    initialize as initialize_andromeda,
)
from .andromeda import router as andromeda_router
from .authentication import authentication_router
from .country import country_router
from .file import file_router
from .frontend import router as frontend_router
from .menu_items import menu_router
from .project_search import (
    initialize_permissions as initialize_project_search_permissions,
)
from .project_search import router as project_search_router
from .service_catalog import (
    initialize_permissions as initialize_service_catalog_permissions,
)
from .service_catalog import router as service_catalog_router
from .services import services_router
from .states import states_router
from .system_status import (
    initialize_permissions as initialize_system_status_permissions,
)
from .system_status import router as system_status_router
from .tickets import initialize_permissions as initialize_ticket_permissions
from .tickets import router as tickets_router
from .version import version_router
from .workflow_manager import initialize_permissions as initialize_workflow_manager
from .workflow_manager import router as workflow_manager_router


def initialize_permissions():
    initialize_project_search_permissions()
    initialize_account_requests_permissions()
    initialize_system_status_permissions()
    initialize_ticket_permissions()
    initialize_service_catalog_permissions()
    initialize_andromeda()
    initialize_workflow_manager()
