import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request, Response
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException

from perseus.documentation.EndpointDeprecationRegistry import (
    EndpointDeprecation,
    apply_endpoint_deprecation,
)


def deprecated_endpoint(
    deprecation: EndpointDeprecation,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(endpoint: Callable[..., Any]) -> Callable[..., Any]:
        setattr(endpoint, "_endpoint_deprecation", deprecation)
        return endpoint

    return decorator


class DeprecatedAPIRoute(APIRoute):
    def __init__(
        self,
        path: str,
        endpoint: Callable[..., Any],
        **kwargs: Any,
    ) -> None:
        deprecation = getattr(endpoint, "_endpoint_deprecation", None)

        if deprecation is not None:
            kwargs["deprecated"] = True

            description = kwargs.get("description") or ""
            deprecation_details = []

            if deprecation.deprecation_date is not None:
                deprecation_details.append(
                    f"Deprecated since {deprecation.deprecation_date.strftime('%d-%m-%Y')}."
                )

            if deprecation.note:
                deprecation_details.append(deprecation.note)

            if deprecation.replacement and not deprecation.note:
                deprecation_details.append(f"Replacement: {deprecation.replacement}.")

            if deprecation.removal_version and not deprecation.note:
                deprecation_details.append(
                    f"Planned removal: {deprecation.removal_version}."
                )

            kwargs["description"] = "\n\n".join(
                part for part in [description, *deprecation_details] if part
            )

        super().__init__(path, endpoint, **kwargs)

    def get_route_handler(
        self,
    ) -> Callable[[Request], Awaitable[Response]]:
        original_handler = super().get_route_handler()
        deprecation = getattr(self.endpoint, "_endpoint_deprecation", None)

        if deprecation is None:
            return original_handler

        async def handler(request: Request) -> Response:
            try:
                response = await original_handler(request)

            except RequestValidationError as exception:
                exception_handler = request.app.exception_handlers.get(
                    RequestValidationError,
                    request_validation_exception_handler,
                )

                result = exception_handler(request, exception)
                response = await result if inspect.isawaitable(result) else result

            except HTTPException as exception:
                exception_handler = (
                    request.app.exception_handlers.get(exception.status_code)
                    or request.app.exception_handlers.get(HTTPException)
                    or http_exception_handler
                )

                result = exception_handler(request, exception)
                response = await result if inspect.isawaitable(result) else result

            parts = deprecation.endpoint.strip("/").split("/")
            service = parts[1] if len(parts) > 1 and parts[0] == "service" else None

            apply_endpoint_deprecation(
                deprecation=deprecation,
                request=request,
                response=response,
                http_method=request.method.lower(),
                endpoint=request.url.path,
                service=service,
            )

            return response

        return handler
