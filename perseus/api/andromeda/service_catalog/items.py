from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, Request
from fastapi.responses import Response
from fastapi.routing import APIRouter

from perseus.api.service_catalog.items import (
    get_service_catalog_item_image_response,
    to_service_catalog_item_response,
)
from perseus.container import Container
from perseus.datamanager import DatabaseManager
from perseus.model.service_catalog.items import (
    ServiceCatalogItemListResponse,
    ServiceCatalogItemPath,
)
from perseus.services.service_catalog.items import ServiceCatalogItemManager

router: APIRouter = APIRouter()


@router.get(
    "/items",
    response_model=ServiceCatalogItemListResponse,
    summary="Fetch all service catalog items",
)
@inject
def get_items(
    request: Request,
    manager: Annotated[
        ServiceCatalogItemManager,
        Depends(Provide[Container.service_catalog_item_manager]),
    ],
) -> ServiceCatalogItemListResponse:
    items = manager.all()

    return ServiceCatalogItemListResponse(
        services=[
            to_service_catalog_item_response(
                item,
                request=request,
                image_route_name="get_andromeda_service_catalog_item_image",
            )
            for item in items
        ]
    )


@router.get(
    "/items/{item_oid}/image",
    response_class=Response,
    summary="Fetch a service catalog item image",
)
@inject
def get_andromeda_service_catalog_item_image(
    path: Annotated[ServiceCatalogItemPath, Depends()],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> Response:
    return get_service_catalog_item_image_response(path.item_oid, db_manager)
