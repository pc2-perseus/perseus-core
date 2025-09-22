import pathlib
import json
from fastapi import APIRouter, status

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.version import PERSEUS_VERSION
from perseus.logger import production_logger, development_logger

version_router: APIRouter = APIRouter()


documentation = EndpointDocumentation("/version", "Retrieve PERSEUS version")
documentation.add_response(
    http_status_code=status.HTTP_200_OK,
    description="Successful request",
    properties=[
        EndpointDocumentationProperty(
            "version",
            EndpointDocumentationPropertyType.STRING,
        )
    ],
    example={"version": "0.1.2+5"},
)


@version_router.get(
    "/version",
    openapi_extra=documentation.to_openapi(),
    tags=["General"],
)
async def get_version() -> dict[str, str]:
    """
    Retrieve the version of the PERSEUS instance.
    """
    build = 0
    try:
        # pylint: disable=W0718
        with open(
            f"{pathlib.Path(__file__).parent.resolve()}/../services/build.json",
            encoding="utf-8",
        ) as f:
            content = json.load(f)
        build += content["build"]
        with open(
            f"{pathlib.Path(__file__).parent.resolve()}/../states/build.json",
            encoding="utf-8",
        ) as f:
            content = json.load(f)
        build += content["build"]
    except Exception:  # noqa
        production_logger.warning("Cannot fetch build version of PERSEUS")
        development_logger.warning(
            "Cannot fetch build version of PERSEUS", exc_info=True
        )
    return {"version": f"{PERSEUS_VERSION}+{build}"}
