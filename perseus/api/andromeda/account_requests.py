from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException, Request

from perseus.container import Container
from perseus.datamanager import Person
from perseus.model.andromeda.account_requests import (
    AccountRequestSubmission,
    OwnAccountRequestResponse,
)
from perseus.security.get_user_from_headers import get_user_from_headers
from perseus.services.account_requests import AccountRequestPersistenceError
from perseus.services.Andromeda.account_requests import (
    AccountRequestAlreadyExistsError,
    AccountRequestConfigurationError,
    AccountRequestConfigurationNotFoundError,
    AccountRequestEligibilityError,
    AccountRequestsDisabledError,
    AccountRequestSubmissionManager,
)

router = APIRouter(prefix="/account-request", tags=["Andromeda - Account Requests"])


def current_person(request: Request) -> Person:
    # The Gateway forwards its authenticated Person. Its core API token is
    # authorized separately by production middleware; body/query OIDs are ignored.
    return get_user_from_headers(request.headers, throw=True)


def http_error(error: Exception) -> HTTPException:
    if isinstance(error, AccountRequestsDisabledError):
        code = 403
    elif isinstance(error, AccountRequestConfigurationNotFoundError):
        code = 404
    elif isinstance(error, AccountRequestAlreadyExistsError):
        code = 409
    elif isinstance(error, AccountRequestEligibilityError):
        code = 400
    else:
        code = 500
    return HTTPException(status_code=code, detail=str(error))


DOMAIN_ERRORS = (
    AccountRequestsDisabledError,
    AccountRequestConfigurationNotFoundError,
    AccountRequestConfigurationError,
    AccountRequestAlreadyExistsError,
    AccountRequestEligibilityError,
    AccountRequestPersistenceError,
)


@router.get(
    "",
    response_model=OwnAccountRequestResponse,
    summary="Fetch own account request status",
)
@inject
def get_request(
    person: Annotated[Person, Depends(current_person)],
    manager: Annotated[
        AccountRequestSubmissionManager,
        Depends(Provide[Container.account_request_submission_manager]),
    ],
) -> OwnAccountRequestResponse:
    try:
        request = manager.find_own(person)
    except DOMAIN_ERRORS as error:
        raise http_error(error) from error
    return OwnAccountRequestResponse(status=None if request is None else request.status)


@router.post(
    "", response_model=OwnAccountRequestResponse, summary="Submit own account request"
)
@inject
def submit_request(
    person: Annotated[Person, Depends(current_person)],
    manager: Annotated[
        AccountRequestSubmissionManager,
        Depends(Provide[Container.account_request_submission_manager]),
    ],
    payload: AccountRequestSubmission | None = None,
) -> OwnAccountRequestResponse:
    try:
        request = manager.submit(
            person,
            False if payload is None else payload.tos_confirmation,
            False if payload is None else payload.privacy_policy_confirmation,
        )
    except DOMAIN_ERRORS as error:
        raise http_error(error) from error
    return OwnAccountRequestResponse(status=request.status)
