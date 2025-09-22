from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from perseus.datamanager import (
    DatabaseManager,
    FrontendMenuItem,
    FrontendMenuItemIcon,
    Role,
)
from perseus.security import CoreRoleName
from perseus.frontend_form import Input

from .BaseService import BaseService


@dataclass
class VerticalCardListServiceEntityContentItem:
    item_id: str
    name: str
    content: str | int | float | None
    edit_element: Input | dict | None = None
    is_project_oid: bool = False


@dataclass
class VerticalCardListServiceEntity:
    entity_id: str
    name: str
    items: list["VerticalCardListServiceEntity"]
    adding_allowed: bool
    editing_allowed: bool
    deleting_allowed: bool
    content: list[VerticalCardListServiceEntityContentItem]
    adding_elements: list[Input]

    def __init__(
        self,
        entity_id: str,
        name: str,
        *items: "VerticalCardListServiceEntity",
        adding_allowed: bool = True,
        editing_allowed: bool = True,
        deleting_allowed: bool = True,
        content: list[VerticalCardListServiceEntityContentItem] | None = None,
        adding_elements: list[Input] | None = None,
    ):
        self.entity_id = entity_id
        self.name = name
        self.items = list(items)
        self.adding_allowed = adding_allowed
        self.editing_allowed = editing_allowed
        self.deleting_allowed = deleting_allowed
        if content is None:
            self.content = []
        else:
            self.content = content
        if adding_elements is None:
            self.adding_elements = []
        else:
            self.adding_elements = adding_elements


class VerticalCardListService(BaseService, ABC):
    @classmethod
    def add_permission(cls, role: CoreRoleName | str) -> bool:
        db_manager = DatabaseManager()
        role = db_manager.get_item(
            Role,
            search_filter={
                "name": role.value if isinstance(role, CoreRoleName) else role
            },
        )
        if role is None:
            return False
        role.add_permission("GET", f"/service/{cls.__name__}/*")
        role.add_permission("POST", f"/service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/service/{cls.__name__}/*")
        role.add_permission("GET", f"/vertical-card-list-service/{cls.__name__}")
        role.add_permission("GET", f"/vertical-card-list-service/{cls.__name__}/*")
        role.add_permission("POST", f"/vertical-card-list-service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/vertical-card-list-service/{cls.__name__}/*")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def add_frontend_menu_item(
        cls, name: str, icon: FrontendMenuItemIcon | None = None
    ) -> bool:
        db_manager = DatabaseManager()
        items = db_manager.get_items(FrontendMenuItem)
        if items is None:
            return False
        if cls.__name__ not in [item.id for item in items]:
            new_item = FrontendMenuItem(
                id=cls.__name__,
                name=name,
                icon=icon,
                keyword="service-VerticalCardListService",
            )
            new_item.add_required_permission("GET", f"/service/{cls.__name__}/*")
            new_item.add_required_permission("POST", f"/service/{cls.__name__}/*")
            new_item.add_required_permission("DELETE", f"/service/{cls.__name__}/*")
            new_item.add_required_permission(
                "GET", f"/vertical-card-list-service/{cls.__name__}"
            )
            new_item.add_required_permission(
                "GET", f"/vertical-card-list-service/{cls.__name__}/*"
            )
            new_item.add_required_permission(
                "POST", f"/vertical-card-list-service/{cls.__name__}/*"
            )
            new_item.add_required_permission(
                "DELETE", f"/vertical-card-list-service/{cls.__name__}/*"
            )
            oid = db_manager.add_item(new_item)
            return oid is not None
        return True

    @classmethod
    @abstractmethod
    def get_entities(cls, **kwargs) -> list[VerticalCardListServiceEntity]:
        pass

    @classmethod
    @abstractmethod
    def edit_entity(cls, entity_id: str, **kwargs) -> dict:
        pass

    @classmethod
    @abstractmethod
    def add_entity(cls, entity_id: str, **kwargs) -> dict:
        pass

    @classmethod
    @abstractmethod
    def delete_entity(cls, entity_id: str, **kwargs) -> dict:
        pass
