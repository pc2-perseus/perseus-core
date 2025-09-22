from perseus.datamanager import DatabaseManager, Role
from perseus.security import CoreRoleName
from perseus.logger import production_logger
from perseus.config import FIRST_OWNER


def initialize_roles():
    """
    Writes the currently available roles to the database.
    """
    production_logger.info("Initializing core roles")
    db_manager = DatabaseManager()
    all_roles = db_manager.get_items(Role)
    all_role_names = [r.name for r in all_roles]
    for role in CoreRoleName:
        if role.value not in all_role_names:
            new_role = Role(name=role.value)
            if role == CoreRoleName.OWNER:
                new_role.users.append(FIRST_OWNER)
            oid = db_manager.add_item(new_role)
            if oid is None:
                production_logger.critical(
                    "PERSEUS cannot add core role %s - aborting startup process",
                    role.value,
                )
                raise RuntimeError()
