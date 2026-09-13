from typing import Annotated

from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, Field

from perseus.services.service_catalog.requests import ServiceCatalogRequestState


class ServiceCatalogRequestResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    oid: str | None = Field(
        default=None,
        alias="_id",
        description="Database object identifier.",
    )
    project_oid: str = Field(..., description="Project object id.")
    compute_project_id: str = Field(..., description="Compute project id.")
    service_catalog_item_oid: str = Field(
        ..., description="Service catalog item object id."
    )
    person_oid: str | None = Field(
        default=None,
        description="Person object id related to this request.",
    )
    current_states: list[str] = Field(
        ..., description="Current request state machine states."
    )


class ServiceCatalogRequestPayload(BaseModel):
    project_oid: str = Field(..., description="Project object id.")
    compute_project_id: str = Field(..., description="Compute project id.")
    service_catalog_item_oid: str = Field(
        ..., description="Service catalog item object id."
    )
    person_oid: str | None = Field(
        default=None,
        description="Optional person object id to create the request for.",
    )


class ServiceCatalogRequestQuery:
    def __init__(
        self,
        project_oid: Annotated[
            str | None,
            Query(description="Optional project object id to filter requests by."),
        ] = None,
        compute_project_id: Annotated[
            str | None,
            Query(description="Optional compute project id to filter requests by."),
        ] = None,
        person_oid: Annotated[
            str | None,
            Query(description="Optional person object id to filter requests by."),
        ] = None,
        requests_hpc_center: Annotated[
            bool | None,
            Query(
                description="Optional flag to filter open HPC center approval requests."
            ),
        ] = None,
        states: Annotated[
            list[ServiceCatalogRequestState] | None,
            Query(description="Optional request states to filter requests by."),
        ] = None,
    ):
        self.project_oid = project_oid
        self.compute_project_id = compute_project_id
        self.person_oid = person_oid
        self.requests_hpc_center = requests_hpc_center
        self.states = states


class ServiceCatalogUserRequestQuery:
    def __init__(
        self,
        project_oid: Annotated[str, Query(description="Project object id.")],
        compute_project_id: Annotated[
            str | None,
            Query(description="Optional compute project id to filter own requests by."),
        ] = None,
    ):
        self.project_oid = project_oid
        self.compute_project_id = compute_project_id


class ServiceCatalogProjectRequestQuery:
    def __init__(
        self,
        project_oid: Annotated[str, Query(description="Project object id.")],
    ):
        self.project_oid = project_oid


class ServiceCatalogRequestPath:
    def __init__(
        self,
        request_oid: Annotated[
            str,
            Path(description="Service catalog request object id."),
        ],
    ):
        self.request_oid = request_oid


class ServiceCatalogRequestDecisionPayload(BaseModel):
    decision: bool = Field(..., description="True to approve, false to reject.")


class ServiceCatalogRequestTargetedDecisionPayload(
    ServiceCatalogRequestDecisionPayload
):
    service_catalog_request_oid: str = Field(
        ...,
        description="Service catalog request object id.",
    )


class ServiceCatalogRequestListResponse(BaseModel):
    requests: list[ServiceCatalogRequestResponse] = Field(
        default_factory=list,
        description="Service catalog requests.",
    )
