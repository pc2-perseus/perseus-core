from typing import Annotated

from dependency_injector.wiring import inject, Provide
from fastapi import HTTPException
from fastapi.params import Depends
from fastapi.routing import APIRouter

from perseus.container import Container
from perseus.datamanager import (
    DatabaseManager,
    Project,
    ServiceCatalogAvailableItem,
    ServiceCatalogItem,
)
from perseus.model import EmptyResponse
from perseus.model.service_catalog.available import (
    ServiceCatalogAvailableItemDeleteQuery,
    ServiceCatalogAvailableItemListResponse,
    ServiceCatalogAvailableItemPayload,
    ServiceCatalogAvailableItemPath,
    ServiceCatalogAvailableItemQuery,
    ServiceCatalogAvailableItemResponse,
)
from perseus.services.service_catalog.available import (
    ServiceCatalogAvailableItemManager,
)

router: APIRouter = APIRouter(prefix="/available")


def to_service_catalog_available_item_response(
    item: ServiceCatalogAvailableItem,
) -> ServiceCatalogAvailableItemResponse:
    return ServiceCatalogAvailableItemResponse(
        _id=None if item.db_id is None else str(item.db_id),
        project_oid=item.project_oid,
        service_catalog_item_oid=item.service_catalog_item_oid,
        enabled_for=item.enabled_for,
        status=item.status,
    )


@router.get("")
@inject
def get(
    manager: Annotated[
        ServiceCatalogAvailableItemManager,
        Depends(Provide[Container.service_catalog_available_item_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    query: Annotated[ServiceCatalogAvailableItemQuery, Depends()],
) -> ServiceCatalogAvailableItemListResponse:
    project = None
    if query.project_oid is not None:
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


@router.post("")
@inject
def create(
    manager: Annotated[
        ServiceCatalogAvailableItemManager,
        Depends(Provide[Container.service_catalog_available_item_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    payload: ServiceCatalogAvailableItemPayload,
) -> ServiceCatalogAvailableItemResponse:
    project = db_manager.get_item(Project, oid=payload.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem,
        oid=payload.service_catalog_item_oid,
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    item = ServiceCatalogAvailableItem(
        project_oid=str(project.db_id),
        service_catalog_item_oid=str(service_catalog_item.db_id),
        enabled_for=payload.enabled_for,
        status=payload.status,
    )

    if not manager.add(item):
        raise HTTPException(
            status_code=500,
            detail="Service catalog available item not created",
        )

    return to_service_catalog_available_item_response(item)


@router.delete("/{available_item_oid}")
@inject
def delete(
    manager: Annotated[
        ServiceCatalogAvailableItemManager,
        Depends(Provide[Container.service_catalog_available_item_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    path: Annotated[ServiceCatalogAvailableItemPath, Depends()],
) -> EmptyResponse:
    item = db_manager.get_item(
        ServiceCatalogAvailableItem,
        oid=path.available_item_oid,
    )
    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Service catalog available item not found",
        )

    if not manager.delete(item):
        raise HTTPException(500, "Could not delete item")

    return EmptyResponse()


@router.delete("")
@inject
def delete_by_item_and_project(
    manager: Annotated[
        ServiceCatalogAvailableItemManager,
        Depends(Provide[Container.service_catalog_available_item_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    query: Annotated[ServiceCatalogAvailableItemDeleteQuery, Depends()],
) -> EmptyResponse:
    project = db_manager.get_item(Project, oid=query.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem,
        oid=query.service_catalog_item_oid,
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    available_items = [
        item
        for item in manager.find_by(project=project)
        if item.service_catalog_item_oid == str(service_catalog_item.db_id)
    ]

    for item in available_items:
        if not manager.delete(item):
            raise HTTPException(500, "Could not delete item")

    return EmptyResponse()
