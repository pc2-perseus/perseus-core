# pylint: disable=E0401
import sys
import os
import time
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Any
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from api import (
    version_router,
    menu_router,
    authentication_router,
    states_router,
    services_router,
    country_router,
    file_router,
)
from config import FRONTEND_URL, PERSEUS_PATH_PREFIX, DEMO
from documentation import openapi
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from logger import development_logger, production_logger
from mockdata import start_demo
from perseus.security import delete_worker_token
from security import check_authentication
from utils import (
    add_cronjob,
    clear_temp,
    startup_cleanup,
    initialize_keys,
    build_checksum,
    initialize_roles,
)
from utils.initialize_services import initialize_services
from utils.initialize_states import initialize_states
from version import PERSEUS_VERSION


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # pylint: disable=C0116,W0718
    primary = True
    if Path("startup-lock").is_file():
        primary = False
    else:
        pid = str(os.getpid())
        f = open("startup-lock", "w")
        f.write(pid)
        f.close()
        time.sleep(10)
        f = open("startup-lock", "r")
        if str(f.read()) != pid:
            primary = False
    if primary:
        os.remove("startup-lock")
        try:
            production_logger.info("PERSEUS is starting up")
            startup_cleanup()
            initialize_keys()
            initialize_roles()
            initialize_services()
            initialize_states()
            build_checksum()
            add_cronjob(clear_temp, "0 3 * * *")
            production_logger.info("PERSEUS started up successfully")
            if DEMO:
                production_logger.info("PERSEUS is started in demo mode")
                production_logger.info("Continue with mockup data generation")
                start_demo()
                production_logger.info("Finished mockup data generation")
        except Exception:
            production_logger.critical("PERSEUS could not finish the startup process")
            development_logger.critical(
                "PERSEUS could not finish the startup process", exc_info=True
            )
            print("A critical error occurred. Exiting.")
            sys.exit(255)
    yield
    production_logger.info("PERSEUS is shutting down")


app = FastAPI(
    lifespan=lifespan,
    swagger_ui_parameters={"docExpansion": "none"},
    root_path=PERSEUS_PATH_PREFIX,
)
app.add_middleware(ProxyHeadersMiddleware)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request, exc):
    # pylint: disable=C0116,W0613
    return Response(content="{}", status_code=422)


@app.middleware("http")
async def preprocessing_request(request: Request, call_next):
    # pylint: disable=C0116
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for is not None:
        client_ip = forwarded_for.split(",")[0].strip()
    else:
        client_ip = request.client.host
    if DEMO:
        client_ip = "XXX.XXX.XXX.XXX"
    production_logger.info(f"{client_ip} requested {request.method} {request.url.path}")
    token = request.headers.get("Perseus-Token")
    if token is None:
        token = request.cookies.get("session", None)
    check = check_authentication(
        endpoint=request.url.path,
        method=request.method,
        token=token,
    )
    if check is None:
        production_logger.warning(
            f"{client_ip} requested {request.method} {request.url.path}, missing valid authentication"
        )
        return Response(content="{}", status_code=401)
    if not check:
        production_logger.warning(
            f"{client_ip} requested {request.method} {request.url.path}, "
            + "this user is not allowed to access this endpoint"
        )
        return Response(content="{}", status_code=403)
    response = await call_next(request)
    if token is not None:
        delete_worker_token(token)
    return response


def manipulate_openapi() -> dict[str, Any]:
    """
    Manipulate OpenAPI documentation for better overview
    :return: OpenAPI documentation object
    :rtype: dict[str, Any]
    """
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="PERSEUS",
        version=PERSEUS_VERSION,
        routes=app.routes,
    )
    app.openapi_schema = openapi(openapi_schema)
    return app.openapi_schema


app.openapi = manipulate_openapi

app.include_router(version_router)
app.include_router(menu_router)
app.include_router(authentication_router)
app.include_router(states_router)
app.include_router(services_router)
app.include_router(country_router)
app.include_router(file_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
