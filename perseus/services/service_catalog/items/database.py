from perseus.datamanager import DatabaseManager, ServiceCatalogItem

from .base import ServiceCatalogItemManager


class DatabaseServiceCatalogItemManager(ServiceCatalogItemManager):
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def all(self) -> list[ServiceCatalogItem]:
        return self.db_manager.get_items(ServiceCatalogItem)

    def find(self, item_oid: str) -> ServiceCatalogItem | None:
        return self.db_manager.get_item(ServiceCatalogItem, oid=item_oid)

    def add(self, item: ServiceCatalogItem) -> bool:
        return self.db_manager.add_item(item) is not None

    def update(self, item: ServiceCatalogItem) -> bool:
        return self.db_manager.add_item(item) is not None

    def delete(self, item: ServiceCatalogItem) -> bool:
        return self.db_manager.delete_item(item) is True
