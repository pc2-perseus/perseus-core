import json
from abc import ABC
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

from perseus.state_machine import (
    StateMachine,
    StateMachineJSONDecoder,
    StateMachineJSONEncoder,
)

from .DatabaseItem import DatabaseItem
from .FrontendMenuItem import FrontendMenuItemIcon
from .kwargs_by_dataclass import kwargs_by_dataclass


class ServiceCatalogActionType(Enum):
    ENABLE = "ENABLE"
    DISABLE = "DISABLE"
    OPEN = "OPEN"
    CLUSTER_USAGE = "CLUSTER_USAGE"


class ServiceCatalogPermission(Enum):
    PI_PC = "PI_PC"
    HPC_CENTER = "HPC_CENTER"


class ServiceCatalogAvailableItemStatus(Enum):
    OFFLINE = "OFFLINE"
    INITIALIZING = "INITIALIZING"
    ONLINE = "ONLINE"


@dataclass(kw_only=True)
class ServiceCatalogAction(DatabaseItem, ABC):
    action_type: ServiceCatalogActionType
    description: str
    data: Any = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["action_type"] = self.action_type.value
        return data

    @classmethod
    def load(cls, **kwargs) -> "ServiceCatalogAction":
        action_type = ServiceCatalogActionType(kwargs["action_type"])
        action_cls = ACTION_CLASSES[action_type]
        return action_cls(
            **kwargs_by_dataclass(
                action_cls,
                **{**kwargs, "action_type": action_type},
            )
        )


@dataclass(kw_only=True)
class ServiceCatalogActionEnable(ServiceCatalogAction):
    action_type: Literal[ServiceCatalogActionType.ENABLE] = (
        ServiceCatalogActionType.ENABLE
    )


@dataclass(kw_only=True)
class ServiceCatalogActionDisable(ServiceCatalogAction):
    action_type: Literal[ServiceCatalogActionType.DISABLE] = (
        ServiceCatalogActionType.DISABLE
    )


@dataclass(kw_only=True)
class ServiceCatalogActionOpen(ServiceCatalogAction):
    action_type: Literal[ServiceCatalogActionType.OPEN] = ServiceCatalogActionType.OPEN
    data: str


@dataclass(kw_only=True)
class ServiceCatalogActionClusterUsage(ServiceCatalogAction):
    action_type: Literal[ServiceCatalogActionType.CLUSTER_USAGE] = (
        ServiceCatalogActionType.CLUSTER_USAGE
    )


ACTION_CLASSES: dict[ServiceCatalogActionType, type[ServiceCatalogAction]] = {
    ServiceCatalogActionType.ENABLE: ServiceCatalogActionEnable,
    ServiceCatalogActionType.DISABLE: ServiceCatalogActionDisable,
    ServiceCatalogActionType.OPEN: ServiceCatalogActionOpen,
    ServiceCatalogActionType.CLUSTER_USAGE: ServiceCatalogActionClusterUsage,
}


@dataclass(kw_only=True)
class ServiceCatalogItem(DatabaseItem):
    available_actions: list[ServiceCatalogAction]
    description: str
    name: str
    required_permissions: list[ServiceCatalogPermission] = field(default_factory=list)
    required_permissions_terms: dict[ServiceCatalogPermission, str] = field(
        default_factory=dict
    )
    tags: list[str] = field(default_factory=list)
    icon: FrontendMenuItemIcon | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["available_actions"] = [
            action.db_repr() for action in self.available_actions
        ]
        data["required_permissions"] = [
            permission.value for permission in self.required_permissions
        ]
        data["required_permissions_terms"] = {
            permission.value: text
            for permission, text in self.required_permissions_terms.items()
        }
        return data

    @classmethod
    def load(cls, **kwargs) -> "ServiceCatalogItem":
        kwargs["available_actions"] = [
            ServiceCatalogAction.load(**data)
            for data in kwargs.get("available_actions", [])
        ]
        kwargs["required_permissions"] = [
            ServiceCatalogPermission(permission)
            for permission in kwargs.get("required_permissions", [])
        ]
        kwargs["required_permissions_terms"] = {
            ServiceCatalogPermission(permission): text
            for permission, text in kwargs.get("required_permissions_terms", {}).items()
        }
        return ServiceCatalogItem(**kwargs)


@dataclass(kw_only=True)
class ServiceCatalogAvailableItem(DatabaseItem):
    project_oid: str = field(metadata={"db": {"index": True}})
    service_catalog_item_oid: str = field(metadata={"db": {"index": True}})
    enabled_for: dict[str, list[str] | Literal[True]] = field(default_factory=dict)
    status: ServiceCatalogAvailableItemStatus | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        if data["status"] is not None:
            data["status"] = data["status"].value
        return data

    @classmethod
    def load(cls, **kwargs) -> "ServiceCatalogAvailableItem":
        if kwargs.get("status") is not None and not isinstance(
            kwargs["status"], ServiceCatalogAvailableItemStatus
        ):
            kwargs["status"] = ServiceCatalogAvailableItemStatus(kwargs["status"])
        return ServiceCatalogAvailableItem(**kwargs)


@dataclass(kw_only=True)
class ServiceCatalogRequest(DatabaseItem):
    project_oid: str = field(metadata={"db": {"index": True}})
    compute_project_id: str = field(metadata={"db": {"index": True}})
    service_catalog_item_oid: str = field(metadata={"db": {"index": True}})
    person_oid: str | None = field(
        default=None, metadata={"db": {"index": True, "sparse": True}}
    )
    state_machine: StateMachine

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["state_machine"] = json.dumps(
            self.state_machine, cls=StateMachineJSONEncoder
        )
        return data

    @classmethod
    def load(cls, **kwargs) -> "ServiceCatalogRequest":
        if not isinstance(kwargs["state_machine"], StateMachine):
            kwargs["state_machine"] = json.loads(
                kwargs["state_machine"], cls=StateMachineJSONDecoder
            )
        return ServiceCatalogRequest(**kwargs)
