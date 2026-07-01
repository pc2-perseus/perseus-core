from .authentication import authentication_router
from .country import country_router
from .file import file_router
from .menu_items import menu_router
from .services import services_router
from .states import states_router
from .tickets import initialize_permissions as initialize_ticket_permissions
from .tickets import router as tickets_router
from .version import version_router


def initialize_permissions():
    initialize_ticket_permissions()
