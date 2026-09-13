from perseus.datamanager import (
    DatabaseManager,
    Project,
    ServiceCatalogAvailableItem,
    ServiceCatalogRequest,
)

from .base import ServiceCatalogAvailableItemManager


class DatabaseServiceCatalogAvailableItemManager(ServiceCatalogAvailableItemManager):
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def find_by(
        self, *, project: Project | None = None
    ) -> list[ServiceCatalogAvailableItem]:
        search_filter = {}
        if project is not None:
            search_filter["project_oid"] = str(project.db_id)

        return self.db_manager.get_items(
            ServiceCatalogAvailableItem,
            search_filter=search_filter,
        )

    def find(self, available_item_oid: str) -> ServiceCatalogAvailableItem | None:
        return self.db_manager.get_item(
            ServiceCatalogAvailableItem,
            oid=available_item_oid,
        )

    def add(self, available_item: ServiceCatalogAvailableItem) -> bool:
        return self.db_manager.add_item(available_item) is not None

    def enable(self, request: ServiceCatalogRequest) -> bool:
        available_item = self.db_manager.get_item(
            ServiceCatalogAvailableItem,
            search_filter={
                "project_oid": request.project_oid,
                "service_catalog_item_oid": request.service_catalog_item_oid,
            },
        )
        if not available_item:
            raise Exception("Item is not available")

        person_oid = request.person_oid
        compute_project_id = request.compute_project_id

        enabled_for = available_item.enabled_for
        if person_oid is None:
            enabled_for[compute_project_id] = True
        elif enabled_for.get(compute_project_id) is not True:
            person_oids = enabled_for.get(compute_project_id, [])
            if not isinstance(person_oids, list):
                person_oids = []
            enabled_for[compute_project_id] = person_oids
            if person_oid not in person_oids:
                person_oids.append(person_oid)

        return self.db_manager.add_item(available_item) is not None

    def delete(self, available_item: ServiceCatalogAvailableItem) -> bool:
        return self.db_manager.delete_item(available_item) is True
