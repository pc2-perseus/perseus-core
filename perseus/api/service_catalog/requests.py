from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import HTTPException, Request
from fastapi.params import Depends
from fastapi.routing import APIRouter

from perseus.container import Container
from perseus.datamanager import (
    DatabaseManager,
    Person,
    Project,
    ServiceCatalogItem,
    ServiceCatalogRequest,
    ServiceCatalogPermission,
)
from perseus.model.service_catalog.requests import (
    ServiceCatalogRequestDecisionPayload,
    ServiceCatalogRequestListResponse,
    ServiceCatalogRequestPayload,
    ServiceCatalogRequestPath,
    ServiceCatalogRequestQuery,
    ServiceCatalogRequestResponse,
)
from perseus.security.get_user_from_session import get_user_from_session
from perseus.services.security import AccessControl
from perseus.services.service_catalog.requests import (
    ServiceCatalogApprovalNotRequiredError,
    ServiceCatalogComputeProjectNotFoundError,
    ServiceCatalogItemNotAvailableError,
    ServiceCatalogRequestAlreadyExistsError,
    ServiceCatalogRequestManager,
    ServiceCatalogRequestState,
    ServiceCatalogRequestStateError,
)

router: APIRouter = APIRouter(prefix="/requests")


def to_service_catalog_request_response(
    service_catalog_request: ServiceCatalogRequest,
) -> ServiceCatalogRequestResponse:
    return ServiceCatalogRequestResponse(
        _id=(
            None
            if service_catalog_request.db_id is None
            else str(service_catalog_request.db_id)
        ),
        project_oid=service_catalog_request.project_oid,
        compute_project_id=service_catalog_request.compute_project_id,
        service_catalog_item_oid=service_catalog_request.service_catalog_item_oid,
        person_oid=service_catalog_request.person_oid,
        current_states=service_catalog_request.state_machine.current_states(),
    )


def ensure_request_state(
    service_catalog_request: ServiceCatalogRequest,
    expected_state: ServiceCatalogRequestState,
):
    current_states = service_catalog_request.state_machine.current_states()
    if current_states != [expected_state.value]:
        raise HTTPException(
            status_code=409,
            detail=f"Request must be in state {expected_state.value}",
        )


@router.get("")
@inject
def get_requests(
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
    query: Annotated[ServiceCatalogRequestQuery, Depends()],
) -> ServiceCatalogRequestListResponse:
    project = None
    if query.project_oid is not None:
        project = db_manager.get_item(Project, oid=query.project_oid)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

    compute_project = None
    if query.compute_project_id is not None:
        if project is None:
            raise HTTPException(
                status_code=400,
                detail="Must provide project_oid when compute_project_id is given",
            )

        compute_project = next(
            x
            for x in project.compute_projects
            if str(x.compute_project_id) == query.compute_project_id
        )
        if compute_project is None:
            raise HTTPException(status_code=404, detail="Compute project not found")

    person = None
    if query.person_oid is not None:
        person = db_manager.get_item(Person, oid=query.person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

    requests = manager.find_by(
        project=project,
        compute_project=compute_project,
        person=person,
        requests_hpc_center=query.requests_hpc_center,
        states=query.states,
    )

    return ServiceCatalogRequestListResponse(
        requests=[
            to_service_catalog_request_response(service_catalog_request)
            for service_catalog_request in requests
        ]
    )


@router.post("")
@inject
def create_request(
    payload: ServiceCatalogRequestPayload,
    request: Request,
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogRequestResponse:
    project = db_manager.get_item(Project, oid=payload.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem,
        oid=payload.service_catalog_item_oid,
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    current_user = get_user_from_session(request, throw=True)
    if current_user is None:
        raise HTTPException(status_code=403, detail="Forbidden")

    person = current_user
    if payload.person_oid is not None:
        person = db_manager.get_item(Person, oid=payload.person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

    try:
        service_catalog_request = manager.add(
            project=project,
            compute_project_id=payload.compute_project_id,
            service_catalog_item=service_catalog_item,
            person=person,
            by=current_user,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except ServiceCatalogComputeProjectNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ServiceCatalogItemNotAvailableError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ServiceCatalogRequestAlreadyExistsError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if service_catalog_request is None:
        raise HTTPException(status_code=500, detail="Could not create request")

    return to_service_catalog_request_response(service_catalog_request)


@router.post("/{request_oid}/decision/pi-pc")
@inject
def decide_request_pi_pc(
    path: Annotated[ServiceCatalogRequestPath, Depends()],
    payload: ServiceCatalogRequestDecisionPayload,
    request: Request,
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    access_control: Annotated[
        AccessControl,
        Depends(Provide[Container.access_control]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogRequestResponse:
    service_catalog_request = db_manager.get_item(
        ServiceCatalogRequest,
        oid=path.request_oid,
    )
    if service_catalog_request is None:
        raise HTTPException(status_code=404, detail="Request not found")

    project = db_manager.get_item(Project, oid=service_catalog_request.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    current_user = get_user_from_session(request, throw=True)
    if not access_control.is_pi_pc(project, str(current_user.db_id)):
        raise HTTPException(status_code=403, detail="Forbidden")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem,
        oid=service_catalog_request.service_catalog_item_oid,
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    ensure_request_state(
        service_catalog_request,
        ServiceCatalogRequestState.REQUESTED,
    )

    try:
        if payload.decision:
            manager.approve(
                request=service_catalog_request,
                permission=ServiceCatalogPermission.PI_PC,
                by=current_user,
            )
        else:
            manager.reject(
                request=service_catalog_request,
                permission=ServiceCatalogPermission.PI_PC,
                by=current_user,
            )
    except ServiceCatalogApprovalNotRequiredError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ServiceCatalogRequestStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500, detail="An unexpected error occurred"
        ) from error

    return to_service_catalog_request_response(service_catalog_request)


@router.post("/{request_oid}/decision/hpc-center")
@inject
def decide_request_hpc_center(
    path: Annotated[ServiceCatalogRequestPath, Depends()],
    payload: ServiceCatalogRequestDecisionPayload,
    request: Request,
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogRequestResponse:
    current_user = get_user_from_session(request, throw=True)

    service_catalog_request = db_manager.get_item(
        ServiceCatalogRequest,
        oid=path.request_oid,
    )
    if service_catalog_request is None:
        raise HTTPException(status_code=404, detail="Request not found")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem,
        oid=service_catalog_request.service_catalog_item_oid,
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    ensure_request_state(
        service_catalog_request,
        ServiceCatalogRequestState.APPROVED_BY_PI_PC,
    )

    try:
        if payload.decision:
            manager.approve(
                request=service_catalog_request,
                permission=ServiceCatalogPermission.HPC_CENTER,
                by=current_user,
            )
        else:
            manager.reject(
                request=service_catalog_request,
                permission=ServiceCatalogPermission.HPC_CENTER,
                by=current_user,
            )
    except ServiceCatalogApprovalNotRequiredError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ServiceCatalogRequestStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500, detail="An unexpected error occurred"
        ) from error

    return to_service_catalog_request_response(service_catalog_request)
