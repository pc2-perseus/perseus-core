from fastapi import APIRouter

from perseus.datamanager import DatabaseManager, Role
from perseus.security import CoreRoleName
from perseus.services.Andromeda.invitations.database import (
    DatabaseInvitationManager,
)
from perseus.utils import add_cronjob

from .account_requests import router as account_requests_router
from .configuration import router as configuration_router
from .project import router as project_router
from .service_catalog import router as service_catalog_router
from .system_status import router as system_status_router
from .tickets import router as tickets_router
from .project_overview import router as project_overview_router

router: APIRouter = APIRouter(prefix="/service/Andromeda")
router.include_router(account_requests_router)
router.include_router(configuration_router)
router.include_router(project_router)
router.include_router(system_status_router)
router.include_router(tickets_router)
router.include_router(project_overview_router)
router.include_router(service_catalog_router)


def initialize():
    db_manager = DatabaseManager()

    for role_name in list(CoreRoleName):
        role = db_manager.get_item(Role, search_filter={"name": role_name.value})
        if role is None:
            continue

        role.add_permission("GET", "/service/Andromeda/project/*")
        role.add_permission("GET", "/service/Andromeda/account-request")
        role.add_permission("POST", "/service/Andromeda/account-request")
        role.add_permission("GET", "/service/Andromeda/project-overview")
        role.add_permission("GET", "/service/Andromeda/project-overview/*")
        role.add_permission("GET", "/service/Andromeda/service-catalog/*")
        role.add_permission("POST", "/service/Andromeda/service-catalog/*")
        role.add_permission("POST", "/service/Andromeda/project/*")
        role.add_permission("DELETE", "/service/Andromeda/project/*")

        db_manager.add_item(role)

    add_cronjob(
        DatabaseInvitationManager().delete_old,
        "0 3 * * *",
        "Delete old Andromeda project user management invitations",
    )
