from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter

from perseus.container import Container
from perseus.datamanager import DatabaseManager, FrontendMenuItem, Role
from perseus.security.CoreRoleName import CoreRoleName

from .available import router as available_router
from .items import router as items_router
from .requests import router as requests_router


@inject
def initialize_permissions(
    db_manager: DatabaseManager = Provide[Container.db_manager],
):
    service_permission_path = "/service-catalog/*"

    role = db_manager.get_item(
        Role,
        search_filter={"name": CoreRoleName.OWNER.value},
    )
    if role:
        role.add_permission(
            "GET",
            service_permission_path,
        )
        role.add_permission(
            "PATCH",
            service_permission_path,
        )
        role.add_permission(
            "POST",
            service_permission_path,
        )
        role.add_permission(
            "DELETE",
            service_permission_path,
        )
        db_manager.add_item(role)

    menu_item = db_manager.get_item(
        FrontendMenuItem,
        search_filter={"id": "ServiceCatalog"},
    )
    if menu_item is None:
        menu_item = FrontendMenuItem(
            id="ServiceCatalog",
            name="Service Catalog",
        )

    menu_item.name = "Service Catalog"
    menu_item.icon = "Storefront"
    menu_item.keyword = "service"
    menu_item.required_permissions.clear()
    menu_item.add_required_permission("GET", service_permission_path)
    menu_item.add_required_permission("POST", service_permission_path)
    menu_item.add_required_permission("DELETE", service_permission_path)

    db_manager.add_item(menu_item)


router: APIRouter = APIRouter(prefix="/service-catalog", tags=["Service Catalog"])
router.include_router(items_router)
router.include_router(available_router)
router.include_router(requests_router)
