import inspect
import pathlib
from datetime import datetime
from json import JSONDecodeError
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status
from fastapi.responses import FileResponse

import perseus.services
from perseus.datamanager import DatabaseManager, ReportingItem
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.documentation.EndpointDeprecationRegistry import (
    EndpointDeprecationRegistry,
    apply_endpoint_deprecation,
)


services_router: APIRouter = APIRouter()

post_documentation = EndpointDocumentation(
    "/service/{service_id}/{sub_path}", "Process a POST request on a service"
)
post_documentation.request_body = EndpointDocumentationProperty(
    "object", EndpointDocumentationPropertyType.OBJECT
)
post_documentation.add_response(status.HTTP_200_OK, "Action was completed successfully")

post_documentation.add_response(status.HTTP_404_NOT_FOUND, "Could not find service")


def _apply_service_deprecation(
    service_id: str,
    http_method: str,
    sub_path: str,
    request: Request,
    response: Response,
) -> dict[str, str]:
    endpoint = f"/service/{service_id}/{sub_path}"

    deprecation = EndpointDeprecationRegistry.find(
        http_method,
        endpoint,
    )

    if deprecation is None:
        return {}

    return apply_endpoint_deprecation(
        deprecation=deprecation,
        request=request,
        response=response,
        http_method=http_method,
        endpoint=endpoint,
        service=service_id,
    )


@services_router.post(
    "/service/{service_id}/{sub_path:path}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def service_post(
    service_id: str,
    sub_path: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Process a POST request on a service.
    """
    # Mirrors the precedence in main.py's preprocessing_request middleware,
    # which uses `is None` rather than truthiness so an empty (but present)
    # Perseus-Token header is used as-is instead of falling back to session.
    fastapi_session = request.headers.get("Perseus-Token")
    if fastapi_session is None:
        fastapi_session = session
    deprecation_headers = _apply_service_deprecation(
        service_id=service_id,
        http_method="post",
        sub_path=sub_path,
        request=request,
        response=response,
    )
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.BaseService)
            and not item[0] == perseus.services.BaseService.__name__
            and item[0] == service_id
        ):
            try:
                return item[1].handle_post(
                    sub_path,
                    **request.query_params,
                    **(await request.json()),
                    fastapi_request=request,
                    fastapi_session=fastapi_session,
                    headers={k: request.headers.get(k) for k in request.headers.keys()},
                )
            except HTTPException as exception:
                exception.headers = {
                    **(exception.headers or {}),
                    **deprecation_headers,
                }
                raise
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return {}
    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


@services_router.get(
    "/service/{service_id}/{sub_path:path}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def service_get(
    service_id: str,
    sub_path: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Process a GET request on a service.
    """
    # Mirrors the precedence in main.py's preprocessing_request middleware,
    # which uses `is None` rather than truthiness so an empty (but present)
    # Perseus-Token header is used as-is instead of falling back to session.
    fastapi_session = request.headers.get("Perseus-Token")
    if fastapi_session is None:
        fastapi_session = session
    deprecation_headers = _apply_service_deprecation(
        service_id=service_id,
        http_method="get",
        sub_path=sub_path,
        request=request,
        response=response,
    )
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.BaseService)
            and not item[0] == perseus.services.BaseService.__name__
            and item[0] == service_id
        ):
            try:
                if sub_path == "check":
                    return {}

                return item[1].handle_get(
                    sub_path,
                    **request.query_params,
                    fastapi_request=request,
                    fastapi_session=fastapi_session,
                    headers={k: request.headers.get(k) for k in request.headers.keys()},
                )
            except HTTPException as exception:
                exception.headers = {
                    **(exception.headers or {}),
                    **deprecation_headers,
                }
                raise
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return {}
    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


@services_router.delete(
    "/service/{service_id}/{sub_path:path}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def service_delete(
    service_id: str, sub_path: str, request: Request, response: Response
):
    """
    Process a DELETE request on a service.
    """
    deprecation_headers = _apply_service_deprecation(
        service_id=service_id,
        http_method="delete",
        sub_path=sub_path,
        request=request,
        response=response,
    )
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.BaseService)
            and not item[0] == perseus.services.BaseService.__name__
            and item[0] == service_id
        ):
            try:
                return item[1].handle_delete(
                    sub_path,
                    **request.query_params,
                    fastapi_request=request,
                    headers={k: request.headers.get(k) for k in request.headers.keys()},
                )
            except HTTPException as exception:
                exception.headers = {
                    **(exception.headers or {}),
                    **deprecation_headers,
                }
                raise
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return {}
    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


"""
@services_router.get(
    "/vertical-card-list-service/{service_id}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def vertical_card_list_service_get_entities(
    service_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.VerticalCardListService)
            and not item[0] == perseus.services.VerticalCardListService.__name__
            and item[0] == service_id
        ):
            try:

                def input_to_json(
                    entities: list[perseus.services.VerticalCardListServiceEntity],
                ) -> list[perseus.services.VerticalCardListServiceEntity]:
                    for entity in entities:
                        for entity_item in entity.content:
                            if entity_item.edit_element is not None:
                                entity_item.edit_element = (
                                    entity_item.edit_element.json_repr()
                                )
                        entity.items = input_to_json(entity.items)
                    return entities

                return input_to_json(
                    item[1].get_entities(
                        **request.query_params,
                        fastapi_request=request,
                        fastapi_session=session,
                    )
                )
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return []
    response.status_code = status.HTTP_404_NOT_FOUND
    return []


@services_router.post(
    "/vertical-card-list-service/{service_id}/{entity_id}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def vertical_card_list_service_edit_entity(
    service_id: str,
    entity_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.VerticalCardListService)
            and not item[0] == perseus.services.VerticalCardListService.__name__
            and item[0] == service_id
        ):
            try:
                return item[1].edit_entity(
                    entity_id,
                    **(await request.json()),
                    fastapi_request=request,
                    fastapi_session=session,
                )
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return []
    response.status_code = status.HTTP_404_NOT_FOUND
    return []


@services_router.post(
    "/vertical-card-list-service/{service_id}/{entity_id}/add",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def vertical_card_list_service_add_entity(
    service_id: str,
    entity_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.VerticalCardListService)
            and not item[0] == perseus.services.VerticalCardListService.__name__
            and item[0] == service_id
        ):
            try:
                return item[1].edit_entity(
                    entity_id,
                    **(await request.json()),
                    fastapi_request=request,
                    fastapi_session=session,
                )
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return []
    response.status_code = status.HTTP_404_NOT_FOUND
    return []


@services_router.delete(
    "/vertical-card-list-service/{service_id}/{entity_id}",
    openapi_extra=post_documentation.to_openapi(),
    tags=["Services"],
)
async def vertical_card_list_service_delete_entity(
    service_id: str,
    entity_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.VerticalCardListService)
            and not item[0] == perseus.services.VerticalCardListService.__name__
            and item[0] == service_id
        ):
            try:
                return item[1].delete_entity(
                    entity_id,
                    **request.query_params,
                    fastapi_request=request,
                    fastapi_session=session,
                )
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return []
    response.status_code = status.HTTP_404_NOT_FOUND
    return []
"""


@services_router.get("/reporting/{reporting_id}", tags=["Services"])
async def get_report(
    reporting_id: str,
    request: Request,
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
):
    """
    Fetches a report
    """
    db_manager = DatabaseManager()
    all_reporting_items = db_manager.get_items(ReportingItem)
    service_id = None
    name = None

    if all_reporting_items is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {}

    for reporting_item in all_reporting_items:
        if str(reporting_item.db_id) == reporting_id:
            service_id = reporting_item.registered_service
            name = reporting_item.name

    if service_id is None or name is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {}

    inspect.getmembers(perseus.services, inspect.isclass)
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.ReportingService)
            and not item[0] == perseus.services.ReportingService.__name__
            and item[0] == service_id
        ):
            try:
                data = item[1].create_reporting_data(
                    **request.query_params,
                    fastapi_request=request,
                    fastapi_session=session,
                )
                return {
                    "name": name,
                    "created_at": datetime.now(),
                    "data": data,
                    "markdown": item[1].create_reporting_markdown(
                        data,
                        **request.query_params,
                        fastapi_request=request,
                        fastapi_session=session,
                    ),
                    "charts": item[1].create_reporting_charts(
                        data,
                        **request.query_params,
                        fastapi_request=request,
                        fastapi_session=session,
                    ),
                    "documents": item[1].create_reporting_documents(
                        data,
                        **request.query_params,
                        fastapi_request=request,
                        fastapi_session=session,
                    ),
                }
            except JSONDecodeError:
                response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
                return {}
    response.status_code = status.HTTP_404_NOT_FOUND
    return {}


@services_router.get("/reporting/chart/{file_name}", tags=["Services"])
async def get_report_chart(file_name: str):
    path = f"{pathlib.Path(__file__).parent.resolve()}/../temp/report-chart-{file_name}"
    return FileResponse(path=path)
