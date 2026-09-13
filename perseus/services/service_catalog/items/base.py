from abc import ABC, abstractmethod

from perseus.datamanager import ServiceCatalogItem


class ServiceCatalogItemManager(ABC):
    @abstractmethod
    def all(self) -> list[ServiceCatalogItem]:
        pass

    @abstractmethod
    def find(self, item_oid: str) -> ServiceCatalogItem | None:
        pass

    @abstractmethod
    def add(self, item: ServiceCatalogItem) -> bool:
        pass

    @abstractmethod
    def update(self, item: ServiceCatalogItem) -> bool:
        pass

    @abstractmethod
    def delete(self, item: ServiceCatalogItem) -> bool:
        pass
