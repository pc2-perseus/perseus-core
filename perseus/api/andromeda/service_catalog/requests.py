from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, Request
from fastapi.routing import APIRouter

from perseus.api.service_catalog.requests import (
    ensure_request_state,
    to_service_catalog_request_response,
)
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
    ServiceCatalogProjectRequestQuery,
    ServiceCatalogRequestListResponse,
    ServiceCatalogRequestPayload,
    ServiceCatalogRequestResponse,
    ServiceCatalogRequestTargetedDecisionPayload,
    ServiceCatalogUserRequestQuery,
)
from perseus.security.get_user_from_headers import get_user_from_headers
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

router: APIRouter = APIRouter()


@router.get(
    "/requests-user",
    response_model=ServiceCatalogRequestListResponse,
    summary="Fetch own service catalog requests",
)
@inject
def get_user_requests(
    request: Request,
    query: Annotated[ServiceCatalogUserRequestQuery, Depends()],
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogRequestListResponse:
    project = db_manager.get_item(Project, oid=query.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    user = get_user_from_headers(request.headers, throw=True)
    if user is None:
        raise HTTPException(status_code=403, detail="Forbidden")

    compute_project = None
    if query.compute_project_id is not None:
        compute_project = next(
            (
                compute_project
                for compute_project in project.compute_projects
                if compute_project.compute_project_id == query.compute_project_id
            ),
            None,
        )
        if compute_project is None:
            raise HTTPException(status_code=404, detail="Compute project not found")

    service_catalog_requests = manager.find_by(
        project=project,
        compute_project=compute_project,
        person=user,
    )

    return ServiceCatalogRequestListResponse(
        requests=[
            to_service_catalog_request_response(service_catalog_request)
            for service_catalog_request in service_catalog_requests
        ]
    )


@router.get(
    "/requests-pi-pc",
    response_model=ServiceCatalogRequestListResponse,
    summary="Fetch project service catalog requests for PI/PC users",
)
@inject
def get_pi_pc_requests(
    request: Request,
    query: Annotated[ServiceCatalogProjectRequestQuery, Depends()],
    manager: Annotated[
        ServiceCatalogRequestManager,
        Depends(Provide[Container.service_catalog_item_request_manager]),
    ],
    access_control: Annotated[
        AccessControl,
        Depends(Provide[Container.access_control]),
    ],
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> ServiceCatalogRequestListResponse:
    project = db_manager.get_item(Project, oid=query.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    user = get_user_from_headers(request.headers, throw=True)
    if user is None or not access_control.is_pi_pc(project, str(user.db_id)):
        raise HTTPException(status_code=403, detail="Forbidden")

    service_catalog_requests = manager.find_by(
        project=project,
        states=[
            ServiceCatalogRequestState.REQUESTED,
            ServiceCatalogRequestState.APPROVED_BY_PI_PC,
        ],
    )

    return ServiceCatalogRequestListResponse(
        requests=[
            to_service_catalog_request_response(service_catalog_request)
            for service_catalog_request in service_catalog_requests
        ]
    )


@router.post(
    "/request",
    response_model=ServiceCatalogRequestResponse,
    summary="Create a service catalog request",
)
@inject
def create_request(
    payload: ServiceCatalogRequestPayload,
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
    project = db_manager.get_item(Project, oid=payload.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem, oid=payload.service_catalog_item_oid
    )
    if service_catalog_item is None:
        raise HTTPException(status_code=404, detail="Service catalog item not found")

    user = get_user_from_headers(request.headers, throw=True)
    if user is None:
        raise HTTPException(status_code=403, detail="Forbidden")

    person = None
    if payload.person_oid is not None:
        person = db_manager.get_item(Person, oid=payload.person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

    user_oid = str(user.db_id)
    user_is_pi_pc = access_control.is_pi_pc(project, user_oid)
    if person is None and not user_is_pi_pc:
        raise HTTPException(
            status_code=403,
            detail="Only PI/PC can request a service for all users",
        )
    if person is not None and not user_is_pi_pc and str(person.db_id) != user_oid:
        raise HTTPException(
            status_code=403,
            detail="Only PI/PC can request a service for another user",
        )

    try:
        service_catalog_request = manager.add(
            project=project,
            compute_project_id=payload.compute_project_id,
            service_catalog_item=service_catalog_item,
            person=person,
            by=user,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except ServiceCatalogComputeProjectNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ServiceCatalogItemNotAvailableError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ServiceCatalogRequestAlreadyExistsError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    return to_service_catalog_request_response(service_catalog_request)


@router.post(
    "/request-decision/pi-pc",
    response_model=ServiceCatalogRequestResponse,
    summary="Approve or reject a service catalog request as PI/PC",
)
@inject
def decide_request_pi_pc(
    payload: ServiceCatalogRequestTargetedDecisionPayload,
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
        oid=payload.service_catalog_request_oid,
    )
    if service_catalog_request is None:
        raise HTTPException(status_code=404, detail="Service catalog request not found")

    project = db_manager.get_item(Project, oid=service_catalog_request.project_oid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    user = get_user_from_headers(request.headers, throw=True)
    if user is None or not access_control.is_pi_pc(project, str(user.db_id)):
        raise HTTPException(status_code=403, detail="Forbidden")

    service_catalog_item = db_manager.get_item(
        ServiceCatalogItem, oid=service_catalog_request.service_catalog_item_oid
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
                by=user,
            )
        else:
            manager.reject(
                request=service_catalog_request,
                permission=ServiceCatalogPermission.PI_PC,
                by=user,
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
