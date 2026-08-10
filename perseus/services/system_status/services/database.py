from perseus.datamanager import (
    Cluster,
    DatabaseManager,
    Resource,
    SystemStatusService,
)
from perseus.services.system_status import UNSET

from . import SystemStatusServiceManager


class DatabaseSystemStatusServiceManager(SystemStatusServiceManager):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def find_by(self) -> list[SystemStatusService]:
        return (
            self.db_manager.get_items(
                SystemStatusService,
                search_filter={"is_active": True},
                sort_by={"display_rank": 1},
            )
            or []
        )

    def add(
        self,
        name: str,
        domain: str,
        cluster: Cluster | None = None,
        linked_resource: Resource | None = None,
        display_rank: int | None = None,
        is_active: bool | None = None,
    ) -> None:
        service = SystemStatusService(
            name=name,
            domain=domain,
            cluster_id=cluster.id if cluster is not None else None,
            linked_resource_id=(
                linked_resource.id if linked_resource is not None else None
            ),
        )

        if display_rank is not None:
            service.display_rank = display_rank
        if is_active is not None:
            service.is_active = is_active

        self._save_service(service)

    def update(
        self,
        service: SystemStatusService,
        name: str | None = None,
        domain: str | None = None,
        cluster: Cluster | None | object = UNSET,
        linked_resource: Resource | None | object = UNSET,
        display_rank: int | None = None,
        is_active: bool | None = None,
    ) -> None:
        if name is not None:
            service.name = name
        if domain is not None:
            service.domain = domain
        if display_rank is not None:
            service.display_rank = display_rank
        if is_active is not None:
            service.is_active = is_active
        if cluster is not UNSET:
            service.cluster_id = cluster.id if cluster is not None else None
        if linked_resource is not UNSET:
            service.linked_resource_id = (
                linked_resource.id if linked_resource is not None else None
            )
        if service.domain == "central_services":
            service.cluster_id = None
            service.linked_resource_id = None

        self._save_service(service)

    def _save_service(self, service: SystemStatusService) -> None:
        if self.db_manager.add_item(service) is None:
            raise RuntimeError("Could not save service")
