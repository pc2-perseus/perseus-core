import os
from typing import Annotated, IO
from urllib.parse import quote

from bson import ObjectId
from dependency_injector.wiring import Provide, inject
from fastapi import File, HTTPException, Request, UploadFile, status
from fastapi.params import Depends
from fastapi.responses import Response
from fastapi.routing import APIRouter
from gridfs.errors import NoFile
from starlette.datastructures import UploadFile as StarletteUploadFile

from perseus.container import Container
from perseus.datamanager import (
    DatabaseManager,
    ServiceCatalogAction,
    ServiceCatalogItem,
)
from perseus.model import EmptyResponse
from perseus.model.service_catalog.items import (
    ServiceCatalogActionResponse,
    ServiceCatalogItemListResponse,
    ServiceCatalogItemPayload,
    ServiceCatalogItemPath,
    ServiceCatalogItemResponse,
    ServiceCatalogItemUpdatePayload,
)
from perseus.services.service_catalog.items import ServiceCatalogItemManager

router: APIRouter = APIRouter(prefix="/items")

IMAGE_IDENTIFIER = "image"
MAX_IMAGE_SIZE = 25 * 1024 * 1024


class NamedFile:
    def __init__(self, file: IO, name: str):
        self.file = file
        self.name = name

    def read(self, *args, **kwargs):
        return self.file.read(*args, **kwargs)

    def seek(self, *args, **kwargs):
        return self.file.seek(*args, **kwargs)

    def tell(self):
        return self.file.tell()


def _validate_image_size(file_obj: IO):
    current_position = file_obj.tell()
    file_obj.seek(0, os.SEEK_END)
    size = file_obj.tell()
    file_obj.seek(current_position)
    if size > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds 25MB limit",
        )


def to_service_catalog_item_response(
    item: ServiceCatalogItem,
    request: Request | None = None,
    image_route_name: str = "get_service_catalog_item_image",
) -> ServiceCatalogItemResponse:
    image_url = None
    if (
        item.db_id is not None
        and IMAGE_IDENTIFIER in item.files
        and request is not None
    ):
        image_url = str(
            request.url_for(
                image_route_name,
                item_oid=str(item.db_id),
            )
        )

    return ServiceCatalogItemResponse(
        _id=None if item.db_id is None else str(item.db_id),
        name=item.name,
        description=item.description,
        available_actions=[
            ServiceCatalogActionResponse(
                action_type=action.action_type,
                description=action.description,
                data=action.data,
            )
            for action in item.available_actions
        ],
        tags=item.tags,
        icon=item.icon,
        image_url=image_url,
        required_permissions=item.required_permissions,
        required_permissions_terms=item.required_permissions_terms,
    )


@router.get("")
@inject
def get(
    request: Request,
    manager: ServiceCatalogItemManager = Depends(
        Provide[Container.service_catalog_item_manager]
    ),
) -> ServiceCatalogItemListResponse:
    services = manager.all()

    return ServiceCatalogItemListResponse(
        services=[
            to_service_catalog_item_response(service, request=request)
            for service in services
        ]
    )


@router.post("")
@inject
def create(
    request: Request,
    payload: ServiceCatalogItemPayload,
    manager: ServiceCatalogItemManager = Depends(
        Provide[Container.service_catalog_item_manager]
    ),
) -> ServiceCatalogItemResponse:
    item = ServiceCatalogItem(
        name=payload.name,
        description=payload.description,
        available_actions=[
            ServiceCatalogAction.load(
                action_type=action.action_type,
                description=action.description,
                data=action.data,
            )
            for action in payload.available_actions
        ],
        tags=payload.tags,
        icon=payload.icon,
        required_permissions=payload.required_permissions,
        required_permissions_terms=payload.required_permissions_terms,
    )

    if not manager.add(item):
        raise HTTPException(status_code=500, detail="Service catalog item not created")

    return to_service_catalog_item_response(item, request=request)


@router.patch("/{item_oid}")
@inject
def update(
    path: Annotated[ServiceCatalogItemPath, Depends()],
    payload: ServiceCatalogItemUpdatePayload,
    request: Request,
    manager: ServiceCatalogItemManager = Depends(
        Provide[Container.service_catalog_item_manager]
    ),
    db_manager: DatabaseManager = Depends(Provide[Container.db_manager]),
) -> ServiceCatalogItemResponse:
    item = db_manager.get_item(ServiceCatalogItem, oid=path.item_oid)
    if item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    if payload.name is not None:
        item.name = payload.name
    if payload.description is not None:
        item.description = payload.description
    if payload.available_actions is not None:
        item.available_actions = [
            ServiceCatalogAction.load(
                action_type=action.action_type,
                description=action.description,
                data=action.data,
            )
            for action in payload.available_actions
        ]
    if payload.tags is not None:
        item.tags = payload.tags
    if "icon" in payload.model_fields_set:
        item.icon = payload.icon
    if payload.required_permissions is not None:
        item.required_permissions = payload.required_permissions
    if payload.required_permissions_terms is not None:
        item.required_permissions_terms = payload.required_permissions_terms

    if not manager.update(item):
        raise HTTPException(status_code=500, detail="Service catalog item not updated")

    return to_service_catalog_item_response(item, request=request)


@router.post(
    "/{item_oid}/image",
    response_model=ServiceCatalogItemResponse,
    summary="Upload or replace a service catalog item image",
)
@inject
def upload_service_catalog_item_image(
    path: Annotated[ServiceCatalogItemPath, Depends()],
    request: Request,
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    file: Annotated[
        UploadFile,
        File(description="Service catalog item image file. Maximum size is 25 MB."),
    ],
) -> ServiceCatalogItemResponse:
    item = db_manager.get_item(ServiceCatalogItem, oid=path.item_oid)
    if item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    if file is None:
        raise HTTPException(status_code=400, detail="Image file is required")

    if not isinstance(file, StarletteUploadFile):
        raise HTTPException(status_code=400, detail="Invalid image upload")

    prepared_file = file.file
    _validate_image_size(prepared_file)

    if prepared_file is None:
        raise HTTPException(status_code=400, detail="Invalid image upload")

    filename = os.path.basename(file.filename or "")
    if filename == "":
        raise HTTPException(status_code=400, detail="Invalid image filename")

    named_file = NamedFile(prepared_file, filename)
    prepared_file.seek(0)

    if (
        db_manager.add_associated_file(
            item=item,
            file=named_file,
            identifier=IMAGE_IDENTIFIER,
            tags="image",
        )
        is None
    ):
        raise HTTPException(status_code=500, detail="Could not upload image")

    return to_service_catalog_item_response(item, request=request)


def get_service_catalog_item_image_response(
    item_oid: str,
    db_manager: DatabaseManager,
) -> Response:
    item = db_manager.get_item(ServiceCatalogItem, oid=item_oid)
    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Service catalog item image not found",
        )

    file_oid = item.files.get(IMAGE_IDENTIFIER)
    if file_oid is None:
        raise HTTPException(
            status_code=404,
            detail="Service catalog item image not found",
        )

    try:
        file = db_manager.get_file(ObjectId(file_oid))
    except NoFile as error:
        raise HTTPException(
            status_code=404,
            detail="Service catalog item image not found",
        ) from error

    return Response(
        content=file.read(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": (
                f'inline; filename="{quote(getattr(file, "filename", "image"))}"'
            ),
        },
    )


@router.get(
    "/{item_oid}/image",
    response_class=Response,
    summary="Fetch a service catalog item image",
)
@inject
def get_service_catalog_item_image(
    path: Annotated[ServiceCatalogItemPath, Depends()],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> Response:
    return get_service_catalog_item_image_response(path.item_oid, db_manager)


@router.delete("/{item_oid}")
@inject
def delete(
    path: Annotated[ServiceCatalogItemPath, Depends()],
    manager: ServiceCatalogItemManager = Depends(
        Provide[Container.service_catalog_item_manager]
    ),
    db_manager: DatabaseManager = Depends(Provide[Container.db_manager]),
) -> EmptyResponse:
    item = db_manager.get_item(ServiceCatalogItem, oid=path.item_oid)
    if item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    if not manager.delete(item):
        raise HTTPException(500, "Could not delete item")

    return EmptyResponse()
