from typing import Annotated, Any

from fastapi import Path
from pydantic import BaseModel, ConfigDict, Field

from perseus.datamanager import (
    FrontendMenuItemIcon,
    ServiceCatalogActionType,
    ServiceCatalogPermission,
)


class ServiceCatalogActionResponse(BaseModel):
    action_type: ServiceCatalogActionType = Field(
        ..., description="Type of action available for this catalog service item"
    )
    description: str = Field(..., description="Description of the available action")
    data: Any = Field(default=None, description="Additional action-specific data")


class ServiceCatalogActionPayload(BaseModel):
    action_type: ServiceCatalogActionType = Field(
        ..., description="Type of action available for this catalog service item"
    )
    description: str = Field(..., description="Description of the available action")
    data: Any = Field(default=None, description="Additional action-specific data")


class ServiceCatalogItemPayload(BaseModel):
    name: str = Field(..., description="Name of catalog service item")
    description: str = Field(..., description="Description of catalog service item")
    available_actions: list[ServiceCatalogActionPayload] = Field(
        default_factory=list,
        description="Actions available for this catalog service item",
    )
    tags: list[str] = Field(
        default_factory=list, description="Tags for this catalog service item"
    )
    icon: FrontendMenuItemIcon | None = Field(
        default=None, description="Icon for this catalog service item"
    )
    required_permissions: list[ServiceCatalogPermission] = Field(
        default_factory=list,
        description="Permissions required to use this catalog service item",
    )
    required_permissions_terms: dict[ServiceCatalogPermission, str] = Field(
        default_factory=dict,
        description="Human-readable terms for required permissions",
    )


class ServiceCatalogItemUpdatePayload(BaseModel):
    name: str | None = Field(default=None, description="Name of catalog service item")
    description: str | None = Field(
        default=None, description="Description of catalog service item"
    )
    available_actions: list[ServiceCatalogActionPayload] | None = Field(
        default=None,
        description="Actions available for this catalog service item",
    )
    tags: list[str] | None = Field(
        default=None, description="Tags for this catalog service item"
    )
    icon: FrontendMenuItemIcon | None = Field(
        default=None, description="Icon for this catalog service item"
    )
    required_permissions: list[ServiceCatalogPermission] | None = Field(
        default=None,
        description="Permissions required to use this catalog service item",
    )
    required_permissions_terms: dict[ServiceCatalogPermission, str] | None = Field(
        default=None,
        description="Human-readable terms for required permissions",
    )


class ServiceCatalogItemPath:
    def __init__(
        self,
        item_oid: Annotated[
            str,
            Path(description="Service catalog item object id."),
        ],
    ):
        self.item_oid = item_oid


class ServiceCatalogItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(
        default=None,
        alias="_id",
        description="Database object identifier.",
    )
    name: str = Field(..., description="Name of catalog service item")
    description: str = Field(..., description="Description of catalog service item")
    available_actions: list[ServiceCatalogActionResponse] = Field(
        default_factory=list,
        description="Actions available for this catalog service item",
    )
    tags: list[str] = Field(
        default_factory=list, description="Tags for this catalog service item"
    )
    icon: FrontendMenuItemIcon | None = Field(
        default=None, description="Icon for this catalog service item"
    )
    image_url: str | None = Field(
        default=None,
        description="URL for the service catalog item image, if one exists.",
    )
    required_permissions: list[ServiceCatalogPermission] = Field(
        default_factory=list,
        description="Permissions required to use this catalog service item",
    )
    required_permissions_terms: dict[ServiceCatalogPermission, str] = Field(
        default_factory=dict,
        description="Human-readable terms for required permissions",
    )


class ServiceCatalogItemListResponse(BaseModel):
    services: list[ServiceCatalogItemResponse] = Field(
        default_factory=list,
        description="Service catalog items.",
    )
