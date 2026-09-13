from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException
from fastapi.routing import APIRouter

from perseus.api.service_catalog.available import (
    to_service_catalog_available_item_response,
)
from perseus.container import Container
from perseus.datamanager import DatabaseManager, Project
from perseus.model.service_catalog.available import (
    ServiceCatalogAvailableItemListResponse,
    ServiceCatalogAvailableItemProjectQuery,
)
from perseus.services.service_catalog.available import (
    ServiceCatalogAvailableItemManager,
)

router: APIRouter = APIRouter()


@router.get(
    "/available",
    response_model=ServiceCatalogAvailableItemListResponse,
    summary="Fetch all available service catalog items",
)
@inject
def get_available_items(
    query: Annotated[ServiceCatalogAvailableItemProjectQuery, Depends()],
    manager: Annotated[
        ServiceCatalogAvailableItemManager,
        Depends(Provide[Container.service_catalog_available_item_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogAvailableItemListResponse:
    project = db_manager.get_item(Project, oid=query.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    available_items = manager.find_by(project=project)

    return ServiceCatalogAvailableItemListResponse(
        available=[
            to_service_catalog_available_item_response(available_item)
            for available_item in available_items
        ]
    )
