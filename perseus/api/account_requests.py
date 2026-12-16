from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException

from perseus.container import Container
from perseus.datamanager import (
    AccountRequest,
    AccountRequestStatus,
    DatabaseManager,
    FrontendMenuItem,
    Role,
)
from perseus.model.account_requests import (
    AccountRequestDecision,
    AccountRequestDecisionPayload,
    AccountRequestListResponse,
    AccountRequestResponse,
)
from perseus.security import CoreRoleName
from perseus.services.account_requests import (
    AccountRequestManager,
    AccountRequestNotFoundError,
    AccountRequestPersistenceError,
    AccountRequestStateError,
)

router = APIRouter(prefix="/service/AccountRequests", tags=["Account Requests"])

ACCOUNT_REQUESTS_ROLES = (
    CoreRoleName.OWNER,
    CoreRoleName.EXPORT_CONTROL_MANAGER,
    CoreRoleName.ALLOCATION_BOARD_DELEGATE,
    CoreRoleName.FORMAL_REVIEWER,
)


@inject
def initialize_permissions(
    db_manager: DatabaseManager = Provide[Container.db_manager],
):
    roles = db_manager.get_items(
        Role,
        search_filter={
            "name": {"$in": [role_name.value for role_name in ACCOUNT_REQUESTS_ROLES]}
        },
    )
    if roles is None:
        raise RuntimeError("Could not fetch Account Requests roles")

    for role in roles:
        role.add_permission("GET", "/service/AccountRequests")
        role.add_permission("POST", "/service/AccountRequests/*")

    if roles and len(db_manager.update_items(Role, roles)) != len(roles):
        raise RuntimeError("Could not save Account Requests permissions")

    menu_item = db_manager.get_item(
        FrontendMenuItem, search_filter={"id": "AccountRequests"}
    )
    if menu_item is None:
        menu_item = FrontendMenuItem(id="AccountRequests", name="Account Requests")
    menu_item.name = "Account Requests"
    menu_item.icon = "AssignmentInd"
    menu_item.keyword = "service"
    menu_item.required_permissions.clear()
    menu_item.add_required_permission("GET", "/service/AccountRequests")
    menu_item.add_required_permission("POST", "/service/AccountRequests/*")
    if db_manager.add_item(menu_item) is None:
        raise RuntimeError("Could not save Account Requests menu item")


def to_response(request: AccountRequest) -> AccountRequestResponse:
    return AccountRequestResponse(
        _id=None if request.db_id is None else str(request.db_id),
        person_oid=request.person_oid,
        tos_confirmation=request.tos_confirmation,
        privacy_policy_confirmation=request.privacy_policy_confirmation,
        status=request.status,
    )


@router.get("", response_model=AccountRequestListResponse)
@inject
def get_requests(
    manager: Annotated[
        AccountRequestManager, Depends(Provide[Container.account_request_manager])
    ],
) -> AccountRequestListResponse:
    try:
        requests = manager.find_open()
    except AccountRequestPersistenceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    return AccountRequestListResponse(requests=[to_response(item) for item in requests])


def decide(
    request_oid: str, status: AccountRequestStatus, manager: AccountRequestManager
) -> AccountRequestResponse:
    try:
        request = manager.decide(request_oid, status)
    except AccountRequestNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except AccountRequestStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except AccountRequestPersistenceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    return to_response(request)


@router.post("/{request_oid}/decision", response_model=AccountRequestResponse)
@inject
def decide_request(
    request_oid: str,
    payload: AccountRequestDecisionPayload,
    manager: Annotated[
        AccountRequestManager, Depends(Provide[Container.account_request_manager])
    ],
) -> AccountRequestResponse:
    status = (
        AccountRequestStatus.APPROVED
        if payload.decision is AccountRequestDecision.APPROVE
        else AccountRequestStatus.DENIED
    )
    return decide(request_oid, status, manager)
