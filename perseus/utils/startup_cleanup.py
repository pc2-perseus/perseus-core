from perseus.datamanager import (
    DatabaseManager,
    Role,
    UserSetting,
    OpenapiDatabaseItem,
    FrontendMenuItem,
    ReportingItem,
)
from perseus.logger import production_logger


def startup_cleanup():
    """
    Deletes outdated database entries.
    """
    production_logger.info("Starting cleanup before initializing PERSEUS")
    db_manager = DatabaseManager()
    all_items = db_manager.get_items(FrontendMenuItem) or []
    response = True
    for item in all_items:
        if not db_manager.delete_item(item):
            response = False
    if not response:
        production_logger.error(
            "PERSEUS was unable to cleanup all frontend menu items - "
            + "this can cause the frontend menu to hold removed or duplicate items"
        )
    all_roles = db_manager.get_items(Role)
    for role in all_roles:
        for permission in role.permissions:
            role.remove_permission(permission[0], permission[1])
        if not db_manager.add_item(role):
            production_logger.critical(
                "Cannot cleanup role %s - this can cause security issues, aborting startup",
                role.name,
            )
            raise RuntimeError(
                f"Cannot cleanup role {role.name} - this can cause security issues, aborting startup"
            )
    all_settings = db_manager.get_items(UserSetting)
    for setting in all_settings:
        if not db_manager.delete_item(setting):
            production_logger.error(
                "PERSEUS was unable to cleanup settings item %s - "
                + "this can cause the frontend menu to hold removed or duplicate items",
                setting.setting_id,
            )
    all_reporting_items = db_manager.get_items(ReportingItem)
    for reporting_item in all_reporting_items:
        if not db_manager.delete_item(reporting_item):
            production_logger.error(
                "PERSEUS was unable to cleanup reporting item %s - "
                + "this can cause the frontend menu to hold removed or duplicate items",
                reporting_item.reporting_id,
            )
    all_openapi_items = db_manager.get_items(OpenapiDatabaseItem)
    for item in all_openapi_items:
        if not db_manager.delete_item(item):
            production_logger.error(
                "PERSEUS was unable to cleanup openapi item %s %s - "
                + "this can cause the OpenAPI page to hold removed or duplicate items",
                item.http_method.upper(),
                item.endpoint,
            )
    production_logger.info("Finished cleanup - Initializing can proceed")
