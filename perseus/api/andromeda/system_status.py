from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from perseus.model.system_status import (
    SystemStatusEntryListResponse,
    SystemStatusEntryResponse,
    SystemStatusServiceListResponse,
    SystemStatusServiceResponse,
)
from perseus.services.system_status.entries import SystemStatusEntryManager
from perseus.services.system_status.entries.database import (
    DatabaseSystemStatusEntryManager,
)
from perseus.services.system_status.services import SystemStatusServiceManager
from perseus.services.system_status.services.database import (
    DatabaseSystemStatusServiceManager,
)

router: APIRouter = APIRouter(
    tags=["Andromeda - System Status"], prefix="/system-status"
)


def get_service_manager() -> SystemStatusServiceManager:
    return DatabaseSystemStatusServiceManager()


def get_entry_manager() -> SystemStatusEntryManager:
    return DatabaseSystemStatusEntryManager()


@router.get(
    "/services",
    response_model=SystemStatusServiceListResponse,
    summary="Fetch active system status services for Andromeda",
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
                files={name: str(file_oid) for name, file_oid in service.files.items()},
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


@router.get(
    "/entries",
    response_model=SystemStatusEntryListResponse,
    summary="Fetch system status entries from the last and future 14 days for Andromeda",
)
def get_entries(
    manager: Annotated[SystemStatusEntryManager, Depends(get_entry_manager)],
) -> SystemStatusEntryListResponse:
    now = datetime.now(tz=timezone.utc)
    start = now - timedelta(days=14)
    end = now + timedelta(days=14)

    try:
        entries = manager.find_by(start=start, end=end)
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not fetch system status entries"
        ) from exception

    return SystemStatusEntryListResponse(
        entries=[
            SystemStatusEntryResponse(
                _id=str(entry.db_id) if entry.db_id is not None else None,
                files={name: str(file_oid) for name, file_oid in entry.files.items()},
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
