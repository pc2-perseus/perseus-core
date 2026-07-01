from typing import Any

from fastapi import HTTPException

from perseus.security import CoreRoleName
from perseus.services import BaseService
from perseus.services.SystemStatus.SystemStatusEntries import SystemStatusEntries
from perseus.services.SystemStatus.SystemStatusServices import SystemStatusServices


class SystemStatus(BaseService):
    @classmethod
    def initialize(cls):
        SystemStatus.add_permission(CoreRoleName.OWNER)
        SystemStatus.add_permission(CoreRoleName.CLUSTER_ADMIN)
        SystemStatus.add_permission(CoreRoleName.SECURITY_MANAGER)

        SystemStatus.add_frontend_menu_item("System Status", "NotificationImportant")

        SystemStatus.add_get_documentation(
            SystemStatusServices.get_get_documentation(),
            description="Returns active system status services ordered by display rank.",
        )
        SystemStatus.add_post_documentation(
            SystemStatusServices.get_post_new_documentation(),
            description=(
                "Creates a system status service. Cluster services require a valid "
                "cluster_id matching Cluster.id. linked_resource_id must match "
                "Resource.id when provided."
            ),
        )
        SystemStatus.add_post_documentation(
            SystemStatusServices.get_post_update_documentation(),
            description=(
                "Updates an existing system status service. The service object id "
                "must exist before updates are applied."
            ),
        )

        SystemStatus.add_get_documentation(
            SystemStatusEntries.get_get_documentation(),
            description="Returns active system status entries.",
        )
        SystemStatus.add_post_documentation(
            SystemStatusEntries.get_post_new_documentation(),
            description=(
                "Creates a system status entry. All service_oids must reference "
                "existing system status services."
            ),
        )
        SystemStatus.add_post_documentation(
            SystemStatusEntries.get_post_update_documentation(),
            description=(
                "Updates an existing system status entry. The entry object id must "
                "exist and all provided service_oids must reference existing services."
            ),
        )
        SystemStatus.add_delete_documentation(
            SystemStatusEntries.get_delete_documentation(),
            description=(
                "Deletes an existing system status entry. The entry object id must "
                "exist before deletion is executed."
            ),
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "services":
            return SystemStatusServices.handle_get(path="", **kwargs)

        if path.startswith("entries"):
            return SystemStatusEntries.handle_get(path="", **kwargs)

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_post(cls, path: str, **kwargs) -> dict[str, Any]:
        if path.startswith("services/"):
            return SystemStatusServices.handle_post(
                path=path.split("/", 1)[1], **kwargs
            )

        if path.startswith("entries/"):
            return SystemStatusEntries.handle_post(path=path.split("/", 1)[1], **kwargs)

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        if path.startswith("services"):
            raise HTTPException(status_code=405, detail="Method not allowed")

        if path.startswith("entries/"):
            return SystemStatusEntries.handle_delete(
                path=path.split("/", 1)[1], **kwargs
            )

        raise HTTPException(status_code=404, detail="Not found")
