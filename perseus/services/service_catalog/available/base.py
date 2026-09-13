from abc import ABC, abstractmethod

from perseus.datamanager import (
    Project,
    ServiceCatalogAvailableItem,
    ServiceCatalogItem,
    ServiceCatalogRequest,
)


class ServiceCatalogAvailableItemManager(ABC):
    @abstractmethod
    def find_by(
        self, *, project: Project | None = None
    ) -> list[ServiceCatalogAvailableItem]:
        pass

    @abstractmethod
    def find(self, available_item_oid: str) -> ServiceCatalogAvailableItem | None:
        pass

    @abstractmethod
    def add(self, available_item: ServiceCatalogAvailableItem) -> bool:
        pass

    @abstractmethod
    def enable(self, request: ServiceCatalogRequest) -> bool:
        pass

    @abstractmethod
    def delete(self, available_item: ServiceCatalogAvailableItem) -> bool:
        pass
