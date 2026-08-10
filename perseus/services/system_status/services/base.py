from abc import ABC, abstractmethod

from perseus.datamanager import Cluster, Resource, SystemStatusService
from perseus.services.system_status import UNSET


class SystemStatusServiceManager(ABC):
    @abstractmethod
    def find_by(self) -> list[SystemStatusService]:
        pass

    @abstractmethod
    def add(
        self,
        name: str,
        domain: str,
        cluster: Cluster | None = None,
        linked_resource: Resource | None = None,
        display_rank: int | None = None,
        is_active: bool | None = None,
    ) -> None:
        pass

    @abstractmethod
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
        pass
