from typing import Annotated, Literal

from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, Field

from perseus.datamanager import ServiceCatalogAvailableItemStatus


class ServiceCatalogAvailableItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(
        default=None,
        alias="_id",
        description="Database object identifier.",
    )
    project_oid: str = Field(..., description="Project object id.")
    service_catalog_item_oid: str = Field(
        ..., description="Service catalog item object id."
    )
    enabled_for: dict[str, list[str] | Literal[True]] = Field(
        default_factory=dict,
        description="Entities this catalog item is enabled for.",
    )
    status: ServiceCatalogAvailableItemStatus | None = Field(
        default=None,
        description="Current availability status for this project item.",
    )


class ServiceCatalogAvailableItemPayload(BaseModel):
    project_oid: str = Field(..., description="Project object id.")
    service_catalog_item_oid: str = Field(
        ..., description="Service catalog item object id."
    )
    enabled_for: dict[str, list[str] | Literal[True]] = Field(
        default_factory=dict,
        description="Entities this catalog item is enabled for.",
    )
    status: ServiceCatalogAvailableItemStatus | None = Field(
        default=None,
        description="Current availability status for this project item.",
    )


class ServiceCatalogAvailableItemQuery:
    def __init__(
        self,
        project_oid: Annotated[
            str | None,
            Query(
                description="Optional project object id to filter available items by."
            ),
        ] = None,
    ):
        self.project_oid = project_oid


class ServiceCatalogAvailableItemProjectQuery:
    def __init__(
        self,
        project_oid: Annotated[str, Query(description="Project object id.")],
    ):
        self.project_oid = project_oid


class ServiceCatalogAvailableItemDeleteQuery:
    def __init__(
        self,
        project_oid: Annotated[str, Query(description="Project object id.")],
        service_catalog_item_oid: Annotated[
            str,
            Query(description="Service catalog item object id."),
        ],
    ):
        self.project_oid = project_oid
        self.service_catalog_item_oid = service_catalog_item_oid


class ServiceCatalogAvailableItemPath:
    def __init__(
        self,
        available_item_oid: Annotated[
            str,
            Path(description="Service catalog available item object id."),
        ],
    ):
        self.available_item_oid = available_item_oid


class ServiceCatalogAvailableItemListResponse(BaseModel):
    available: list[ServiceCatalogAvailableItemResponse] = Field(
        default_factory=list,
        description="Available service catalog items.",
    )
