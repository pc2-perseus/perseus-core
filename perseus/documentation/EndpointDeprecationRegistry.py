import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from email.utils import format_datetime
from re import Pattern

from fastapi import Request, Response

from perseus.datamanager import OpenapiDatabaseItemMethod
from perseus.security.get_request_caller import get_request_caller


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EndpointDeprecation:
    endpoint: str
    http_method: OpenapiDatabaseItemMethod
    deprecation_date: date | None = None
    replacement: str | None = None
    removal_version: str | None = None
    removal_date: date | None = None
    note: str | None = None


class EndpointDeprecationRegistry:
    _deprecations: list[
        tuple[
            EndpointDeprecation,
            Pattern[str],
        ]
    ] = []

    @classmethod
    def register(
        cls,
        deprecation: EndpointDeprecation,
    ) -> None:
        pattern = cls._compile_endpoint_pattern(
            deprecation.endpoint,
        )

        cls._deprecations.append(
            (
                deprecation,
                pattern,
            )
        )

    @classmethod
    def find(
        cls,
        http_method: OpenapiDatabaseItemMethod,
        endpoint: str,
    ) -> EndpointDeprecation | None:
        for deprecation, pattern in cls._deprecations:
            if deprecation.http_method != http_method:
                continue

            if pattern.fullmatch(endpoint):
                return deprecation

        return None

    @classmethod
    def clear(cls) -> None:
        cls._deprecations.clear()

    @staticmethod
    def _compile_endpoint_pattern(
        endpoint: str,
    ) -> Pattern[str]:
        escaped_endpoint = re.escape(endpoint)

        pattern = re.sub(
            r"\\\{[^{}]+\\\}",
            r"[^/]+",
            escaped_endpoint,
        )

        return re.compile(
            f"^{pattern}$",
        )


def apply_endpoint_deprecation(
    deprecation: EndpointDeprecation,
    request: Request,
    response: Response,
    http_method: str,
    endpoint: str,
    service: str | None = None,
) -> dict[str, str]:
    caller = get_request_caller(request)

    headers: dict[str, str] = {}

    if deprecation.deprecation_date is not None:
        deprecation_datetime = datetime.combine(
            deprecation.deprecation_date,
            time.min,
            tzinfo=timezone.utc,
        )

        headers["Deprecation"] = f"@{int(deprecation_datetime.timestamp())}"

    if deprecation.removal_date is not None:
        sunset_datetime = datetime.combine(
            deprecation.removal_date,
            time.min,
            tzinfo=timezone.utc,
        )

        headers["Sunset"] = format_datetime(
            sunset_datetime,
            usegmt=True,
        )

    if deprecation.replacement is not None:
        headers["Link"] = f'<{deprecation.replacement}>; rel="successor-version"'

    response.headers.update(headers)

    logger.warning(
        "Deprecated endpoint called: service=%s method=%s endpoint=%s caller=%s",
        service or "unknown",
        http_method.upper(),
        endpoint,
        caller or "unknown",
    )

    return headers
