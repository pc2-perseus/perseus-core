from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from perseus.datamanager import SystemStatusCategory


class SystemStatusServicePayload(BaseModel):
    name: str = Field(..., description="Human-readable service name.")
    domain: Literal["cluster", "central_services"] = Field(
        ..., description="Service domain."
    )
    cluster_id: str | None = Field(
        default=None,
        description="Cluster id for cluster-scoped services.",
    )
    linked_resource_id: str | None = Field(
        default=None,
        description="Optional linked resource id.",
    )
    display_rank: int | None = Field(
        default=None,
        description="Sort position used by the frontend.",
    )
    is_active: bool | None = Field(
        default=None,
        description="Whether the service is active.",
    )


class SystemStatusServiceUpdatePayload(BaseModel):
    name: str | None = Field(default=None, description="Human-readable service name.")
    domain: Literal["cluster", "central_services"] | None = Field(
        default=None,
        description="Service domain.",
    )
    cluster_id: str | None = Field(
        default=None,
        description="Cluster id for cluster-scoped services.",
    )
    linked_resource_id: str | None = Field(
        default=None,
        description="Optional linked resource id.",
    )
    display_rank: int | None = Field(
        default=None,
        description="Sort position used by the frontend.",
    )
    is_active: bool | None = Field(
        default=None,
        description="Whether the service is active.",
    )


class SystemStatusServiceResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(default=None, alias="_id")
    files: dict[str, str] = Field(default_factory=dict)
    file_tags: dict[str, list[str]] = Field(default_factory=dict)
    name: str
    domain: Literal["cluster", "central_services"]
    cluster_id: str | None = None
    linked_resource_id: str | None = None
    display_rank: int
    is_active: bool


class SystemStatusServiceListResponse(BaseModel):
    services: list[SystemStatusServiceResponse] = Field(default_factory=list)


class EntryFilterParams(BaseModel):
    start: datetime | None = Field(
        default=None,
        description="Optional lower bound for matching entry timestamps.",
    )
    end: datetime | None = Field(
        default=None,
        description="Optional upper bound for matching entry timestamps.",
    )


class SystemStatusEntryPayload(BaseModel):
    service_oids: list[str] = Field(
        ...,
        description="System status service object ids.",
    )
    title: str = Field(..., description="Entry title.")
    description: str = Field(..., description="Entry description.")
    category: SystemStatusCategory = Field(..., description="Status category.")
    status_type: str = Field(..., description="Free-form status type.")
    start: datetime | None = Field(
        default=None,
        description="Optional active-from timestamp.",
    )
    end: datetime | None = Field(
        default=None,
        description="Optional active-until timestamp.",
    )
    global_alert: bool | None = Field(
        default=None,
        description="Whether this entry is highlighted globally.",
    )


class SystemStatusEntryUpdatePayload(BaseModel):
    service_oids: list[str] | None = Field(
        default=None,
        description="System status service object ids.",
    )
    title: str | None = Field(default=None, description="Entry title.")
    description: str | None = Field(default=None, description="Entry description.")
    category: SystemStatusCategory | None = Field(
        default=None,
        description="Status category.",
    )
    status_type: str | None = Field(
        default=None,
        description="Free-form status type.",
    )
    start: datetime | None = Field(
        default=None,
        description="Optional active-from timestamp.",
    )
    end: datetime | None = Field(
        default=None,
        description="Optional active-until timestamp.",
    )
    global_alert: bool | None = Field(
        default=None,
        description="Whether this entry is highlighted globally.",
    )


class SystemStatusEntryResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(default=None, alias="_id")
    files: dict[str, str] = Field(default_factory=dict)
    file_tags: dict[str, list[str]] = Field(default_factory=dict)
    service_oids: list[str]
    title: str
    description: str
    category: SystemStatusCategory
    status_type: str
    start: datetime | None = None
    end: datetime | None = None
    global_alert: bool


class SystemStatusEntryListResponse(BaseModel):
    entries: list[SystemStatusEntryResponse] = Field(default_factory=list)
