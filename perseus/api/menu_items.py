from typing import Annotated
from fastapi import APIRouter, Cookie, status

from perseus.datamanager import (
    AccountRequest,
    AccountRequestStatus,
    DatabaseManager,
    FrontendMenuItem,
    ServiceCatalogRequest,
)
from perseus.security import get_token_username, get_user_permissions
from perseus.services.service_catalog.requests import ServiceCatalogRequestState
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


menu_router: APIRouter = APIRouter()

documentation = EndpointDocumentation("/menu-items", "Retrieve frontend menu items")
documentation.add_response(
    http_status_code=status.HTTP_200_OK,
    description="Successful request",
    properties=[
        EndpointDocumentationProperty(
            "items",
            EndpointDocumentationPropertyType.ARRAY,
            items=EndpointDocumentationProperty(
                "items",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "id", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "name", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "icon",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "keyword",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "notifications",
                        EndpointDocumentationPropertyType.NUMBER,
                    ),
                ],
            ),
        )
    ],
    example={
        "items": [
            {
                "id": "formal-review",
                "name": "Formal Review",
                "icon": "Grading",
                "notifications": 2,
            }
        ]
    },
)


def _service_catalog_notification_count(db_manager: DatabaseManager) -> int:
    requests = db_manager.get_items(ServiceCatalogRequest) or []
    return len(
        [
            request
            for request in requests
            if [ServiceCatalogRequestState.APPROVED_BY_PI_PC.value]
            == request.state_machine.current_states()
        ]
    )


def _account_requests_notification_count(db_manager: DatabaseManager) -> int:
    requests = (
        db_manager.get_items(
            AccountRequest,
            search_filter={
                "$or": [
                    {"status": AccountRequestStatus.OPEN.value},
                    {"status": {"$exists": False}},
                ]
            },
        )
        or []
    )
    return len(requests)


@menu_router.get(
    "/menu-items",
    openapi_extra=documentation.to_openapi(),
    tags=["General"],
)
async def get_menu_items(
    session: Annotated[str | None, Cookie()] = None,
) -> dict[str, list]:
    """
    Retrieve all menu items the logged-in user has access to.
    """
    db_manager = DatabaseManager()
    all_items = db_manager.get_items(FrontendMenuItem) or []
    returning_items = []

    if session is not None:
        token_username = get_token_username(session)
        if token_username is not None:
            permissions = get_user_permissions(token_username)
            for item in all_items:
                if all(
                    required_permission in permissions
                    for required_permission in item.required_permissions
                ):
                    notifications = item.notifications
                    if item.id == "ServiceCatalog":
                        notifications = _service_catalog_notification_count(db_manager)
                    elif item.id == "AccountRequests":
                        notifications = _account_requests_notification_count(db_manager)
                    returning_items.append(
                        {
                            "id": item.id,
                            "name": item.name,
                            "icon": item.icon,
                            "keyword": item.keyword,
                            "notifications": notifications,
                        }
                    )
    return {"items": returning_items}
