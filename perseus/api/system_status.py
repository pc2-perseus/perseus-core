from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from perseus.datamanager import (
    Cluster,
    DatabaseManager,
    FrontendMenuItem,
    Resource,
    Role,
    SystemStatusEntry,
    SystemStatusService,
)
from perseus.model.system_status import (
    EntryFilterParams,
    SystemStatusEntryListResponse,
    SystemStatusEntryPayload,
    SystemStatusEntryResponse,
    SystemStatusEntryUpdatePayload,
    SystemStatusServiceListResponse,
    SystemStatusServicePayload,
    SystemStatusServiceResponse,
    SystemStatusServiceUpdatePayload,
)
from perseus.model.tickets import Response
from perseus.security import CoreRoleName
from perseus.services.system_status import UNSET
from perseus.services.system_status.entries import (
    SystemStatusEntryManager,
)
from perseus.services.system_status.entries.database import (
    DatabaseSystemStatusEntryManager,
)
from perseus.services.system_status.services import (
    SystemStatusServiceManager,
)
from perseus.services.system_status.services.database import (
    DatabaseSystemStatusServiceManager,
)

router: APIRouter = APIRouter(
    tags=["System Status"],
    prefix="/service/SystemStatus",
)
SERVICE_NAME = "SystemStatus"
SERVICE_PERMISSION_PATH = f"/service/{SERVICE_NAME}/*"
SERVICE_ROLES = (
    CoreRoleName.OWNER,
    CoreRoleName.CLUSTER_ADMIN,
    CoreRoleName.SECURITY_MANAGER,
    CoreRoleName.SUPPORT_L1,
    CoreRoleName.SUPPORT_L2,
    CoreRoleName.SUPPORT_L3,
)


def initialize_permissions():
    db_manager = DatabaseManager()

    for role_name in SERVICE_ROLES:
        role = db_manager.get_item(Role, search_filter={"name": role_name.value})
        if role is None:
            continue

        role.add_permission("GET", SERVICE_PERMISSION_PATH)
        role.add_permission("POST", SERVICE_PERMISSION_PATH)
        role.add_permission("DELETE", SERVICE_PERMISSION_PATH)

        db_manager.add_item(role)

    menu_item = db_manager.get_item(
        FrontendMenuItem,
        search_filter={"id": SERVICE_NAME},
    )
    if menu_item is None:
        menu_item = FrontendMenuItem(
            id=SERVICE_NAME,
            name="System Status",
        )

    menu_item.name = "System Status"
    menu_item.icon = "NotificationImportant"
    menu_item.keyword = "service"
    menu_item.required_permissions.clear()
    menu_item.add_required_permission("GET", SERVICE_PERMISSION_PATH)
    menu_item.add_required_permission("POST", SERVICE_PERMISSION_PATH)
    menu_item.add_required_permission("DELETE", SERVICE_PERMISSION_PATH)

    db_manager.add_item(menu_item)


def get_service_manager() -> SystemStatusServiceManager:
    return DatabaseSystemStatusServiceManager()


def get_entry_manager() -> SystemStatusEntryManager:
    return DatabaseSystemStatusEntryManager()


def get_database_manager() -> DatabaseManager:
    return DatabaseManager()


def get_service(
    db_manager: DatabaseManager,
    service_oid: str,
) -> SystemStatusService:
    service = db_manager.get_item(SystemStatusService, oid=service_oid)
    if service is None:
        raise HTTPException(status_code=404, detail="Service not found")

    return service


def get_entry(
    db_manager: DatabaseManager,
    entry_oid: str,
) -> SystemStatusEntry:
    entry = db_manager.get_item(SystemStatusEntry, oid=entry_oid)
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")

    return entry


def get_cluster(
    db_manager: DatabaseManager,
    cluster_id: str | None,
) -> Cluster | None:
    if cluster_id is None:
        return None

    cluster = db_manager.get_item(Cluster, search_filter={"id": cluster_id})
    if cluster is None:
        raise HTTPException(status_code=404, detail="Cluster not found")

    return cluster


def get_resource(
    db_manager: DatabaseManager,
    resource_id: str | None,
) -> Resource | None:
    if resource_id is None:
        return None

    resource = db_manager.get_item(Resource, search_filter={"id": resource_id})
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    return resource


def get_services_by_oids(
    db_manager: DatabaseManager,
    service_oids: list[str],
) -> list[SystemStatusService]:
    return [get_service(db_manager, service_oid) for service_oid in service_oids]


def files_response(item) -> dict[str, str]:
    return {name: str(file_oid) for name, file_oid in item.files.items()}


def validate_service_references(
    domain: str | None,
    cluster: Cluster | None,
    linked_resource: Resource | None,
) -> None:
    if domain == "cluster" and cluster is None:
        raise HTTPException(status_code=400, detail="Missing required fields")

    if linked_resource is not None and domain == "cluster":
        if cluster is None or linked_resource.cluster_id != cluster.id:
            raise HTTPException(
                status_code=400,
                detail="Linked resource does not belong to the selected cluster",
            )


@router.get(
    "/services",
    response_model=SystemStatusServiceListResponse,
    summary="Fetch active system status services",
)
def get_services(
    manager: Annotated[SystemStatusServiceManager, Depends(get_service_manager)],
) -> SystemStatusServiceListResponse:
    try:
        services = manager.find_by()
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not fetch system status services"
        ) from exception

    return SystemStatusServiceListResponse(
        services=[
            SystemStatusServiceResponse(
                _id=str(service.db_id) if service.db_id is not None else None,
                files=files_response(service),
                file_tags=service.file_tags,
                name=service.name,
                domain=service.domain,
                cluster_id=service.cluster_id,
                linked_resource_id=service.linked_resource_id,
                display_rank=service.display_rank,
                is_active=service.is_active,
            )
            for service in services
        ]
    )


@router.post(
    "/services/new",
    response_model=Response,
    summary="Create a system status service",
)
def create_service(
    payload: SystemStatusServicePayload,
    db_manager: Annotated[DatabaseManager, Depends(get_database_manager)],
    manager: Annotated[SystemStatusServiceManager, Depends(get_service_manager)],
) -> Response:
    if payload.domain == "central_services":
        cluster = None
        linked_resource = None
    else:
        cluster = get_cluster(db_manager, payload.cluster_id)
        linked_resource = get_resource(db_manager, payload.linked_resource_id)

    validate_service_references(payload.domain, cluster, linked_resource)

    try:
        manager.add(
            name=payload.name,
            domain=payload.domain,
            cluster=cluster,
            linked_resource=linked_resource,
            display_rank=payload.display_rank,
            is_active=payload.is_active,
        )
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not create system status service"
        ) from exception

    return Response(result=True)


@router.post(
    "/services/{service_oid}",
    response_model=Response,
    summary="Update a system status service",
)
def update_service(
    service_oid: str,
    payload: SystemStatusServiceUpdatePayload,
    db_manager: Annotated[DatabaseManager, Depends(get_database_manager)],
    manager: Annotated[SystemStatusServiceManager, Depends(get_service_manager)],
) -> Response:
    service = get_service(db_manager, service_oid)

    if payload.domain == "central_services":
        cluster = None
        linked_resource = None
    else:
        cluster = (
            get_cluster(db_manager, payload.cluster_id)
            if "cluster_id" in payload.model_fields_set
            else UNSET
        )
        linked_resource = (
            get_resource(db_manager, payload.linked_resource_id)
            if "linked_resource_id" in payload.model_fields_set
            else UNSET
        )

        needs_validation = (
            payload.domain == "cluster"
            or cluster is not UNSET
            or linked_resource is not UNSET
        )
        if needs_validation:
            effective_cluster = cluster
            if effective_cluster is UNSET:
                effective_cluster = get_cluster(db_manager, service.cluster_id)

            effective_linked_resource = linked_resource
            if effective_linked_resource is UNSET:
                effective_linked_resource = get_resource(
                    db_manager,
                    service.linked_resource_id,
                )

            validate_service_references(
                payload.domain if payload.domain is not None else service.domain,
                effective_cluster,
                effective_linked_resource,
            )

    try:
        manager.update(
            service=service,
            name=payload.name,
            domain=payload.domain,
            cluster=cluster,
            linked_resource=linked_resource,
            display_rank=payload.display_rank,
            is_active=payload.is_active,
        )
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not update system status service"
        ) from exception

    return Response(result=True)


@router.get(
    "/entries",
    response_model=SystemStatusEntryListResponse,
    summary="Fetch current and upcoming system status entries",
)
def get_entries(
    manager: Annotated[SystemStatusEntryManager, Depends(get_entry_manager)],
    filter_params: Annotated[EntryFilterParams, Depends()],
) -> SystemStatusEntryListResponse:
    try:
        entries = manager.find_by(
            start=filter_params.start,
            end=filter_params.end,
        )
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not fetch system status entries"
        ) from exception

    return SystemStatusEntryListResponse(
        entries=[
            SystemStatusEntryResponse(
                _id=str(entry.db_id) if entry.db_id is not None else None,
                files=files_response(entry),
                file_tags=entry.file_tags,
                service_oids=entry.service_oids,
                title=entry.title,
                description=entry.description,
                category=entry.category,
                status_type=entry.status_type,
                start=entry.start,
                end=entry.end,
                global_alert=entry.global_alert,
            )
            for entry in entries
        ]
    )


@router.post(
    "/entries/new",
    response_model=Response,
    summary="Create a system status entry",
)
def create_entry(
    payload: SystemStatusEntryPayload,
    db_manager: Annotated[DatabaseManager, Depends(get_database_manager)],
    manager: Annotated[SystemStatusEntryManager, Depends(get_entry_manager)],
) -> Response:
    services = get_services_by_oids(db_manager, payload.service_oids)

    try:
        manager.add(
            services=services,
            title=payload.title,
            description=payload.description,
            category=payload.category,
            status_type=payload.status_type,
            start=payload.start,
            end=payload.end,
            global_alert=payload.global_alert,
        )
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not create system status entry"
        ) from exception

    return Response(result=True)


@router.post(
    "/entries/{entry_oid}",
    response_model=Response,
    summary="Update a system status entry",
)
def update_entry(
    entry_oid: str,
    payload: SystemStatusEntryUpdatePayload,
    db_manager: Annotated[DatabaseManager, Depends(get_database_manager)],
    manager: Annotated[SystemStatusEntryManager, Depends(get_entry_manager)],
) -> Response:
    entry = get_entry(db_manager, entry_oid)
    services = (
        get_services_by_oids(db_manager, payload.service_oids)
        if "service_oids" in payload.model_fields_set
        else UNSET
    )
    start = payload.start if "start" in payload.model_fields_set else UNSET
    end = payload.end if "end" in payload.model_fields_set else UNSET

    try:
        manager.update(
            entry=entry,
            services=services,
            title=payload.title,
            description=payload.description,
            category=payload.category,
            status_type=payload.status_type,
            start=start,
            end=end,
            global_alert=payload.global_alert,
        )
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not update system status entry"
        ) from exception

    return Response(result=True)


@router.delete(
    "/entries/{entry_oid}",
    response_model=Response,
    summary="Delete a system status entry",
)
def delete_entry(
    entry_oid: str,
    db_manager: Annotated[DatabaseManager, Depends(get_database_manager)],
    manager: Annotated[SystemStatusEntryManager, Depends(get_entry_manager)],
) -> Response:
    entry = get_entry(db_manager, entry_oid)

    try:
        manager.delete(entry)
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not delete system status entry"
        ) from exception

    return Response(result=True)
