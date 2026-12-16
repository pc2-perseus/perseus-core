# pylint: disable=E0401
import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, RedirectResponse
from logger import development_logger, production_logger
from mockdata import start_demo
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from perseus.api import (
    account_requests_router,
    andromeda_router,
    authentication_router,
    country_router,
    file_router,
    frontend_router,
    initialize_permissions,
    menu_router,
    project_search_router,
    service_catalog_router,
    services_router,
    states_router,
    system_status_router,
    tickets_router,
    version_router,
    workflow_manager_router,
)
from perseus.config import (
    DEMO,
    FRONTEND_URL,
    PERSEUS_BACKUP_RESTORE_ID,
    PERSEUS_PATH_PREFIX,
    RESTORE_BACKUPS,
)
from perseus.container import Container
from perseus.datamanager import DatabaseManager
from perseus.documentation import openapi
from perseus.security import (
    check_authentication,
    check_browser_file_request,
    delete_worker_token,
    get_file_login_redirect_url,
)
from perseus.services.project_workflow.engine.initialize_workflow_engine import (
    initialize_workflow_engine,
    initialize_workflow_event_listener,
)
from perseus.utils import (
    add_cronjob,
    build_checksum,
    clear_temp,
    initialize_keys,
    initialize_roles,
    startup_cleanup,
    validate_configuration,
)
from perseus.utils.initialize_services import initialize_services
from perseus.utils.initialize_states import initialize_states
from perseus.version import PERSEUS_VERSION

PERSEUS_TOKEN_SECURITY_SCHEME_NAME = "PerseusToken"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # pylint: disable=C0116,W0718

    try:
        validate_configuration()
    except ValueError as exc:
        production_logger.critical("Invalid EMAIL_REPLY_TO configuration: %s", exc)
        development_logger.critical(
            "Invalid EMAIL_REPLY_TO configuration", exc_info=True
        )
        raise RuntimeError(
            "PERSEUS startup failed: invalid EMAIL_REPLY_TO configuration"
        ) from exc

    workflow_event_listener = None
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

    # Blinker signals are process-local, so every worker that can emit one
    # needs its own listener to persist the event for the primary engine.
    workflow_event_listener = initialize_workflow_event_listener(container)

    _app.container.wire()

    if primary:
        os.remove("startup-lock")
        try:
            production_logger.info("PERSEUS is starting up")
            startup_cleanup()
            initialize_keys()
            initialize_roles()
            initialize_permissions()
            initialize_services()
            initialize_workflow_engine(container)
            initialize_states()
            build_checksum()
            add_cronjob(clear_temp, "0 3 * * *")
            if RESTORE_BACKUPS and PERSEUS_BACKUP_RESTORE_ID:
                production_logger.info(
                    "Restoring backup '%s'",
                    PERSEUS_BACKUP_RESTORE_ID,
                )
                db_manager = DatabaseManager()
                if db_manager.restore_from_backup(PERSEUS_BACKUP_RESTORE_ID):
                    production_logger.info(
                        "Restore finished. Unset RESTORE_BACKUPS and PERSEUS_BACKUP_RESTORE_ID before the next restart."
                    )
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
            print("A critical error occurred. Exiting.")  # noqa: T201
            sys.exit(255)
    try:
        yield
    finally:
        if workflow_event_listener is not None:
            workflow_event_listener.close()
        production_logger.info("PERSEUS is shutting down")


container = Container()

app = FastAPI(
    lifespan=lifespan,
    swagger_ui_parameters={"docExpansion": "none"},
    root_path=PERSEUS_PATH_PREFIX,
)
app.add_middleware(ProxyHeadersMiddleware)
app.container = container


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request, exc):
    # pylint: disable=C0116,W0613
    development_logger.warning(
        f"{request.method} {request.url.path} failed request validation: {exc.errors()}"
    )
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
        if check_browser_file_request(request):
            return RedirectResponse(
                url=get_file_login_redirect_url(request),
                status_code=302,
            )
        return Response(content="{}", status_code=401)
    if not check:
        production_logger.warning(
            f"{client_ip} requested {request.method} {request.url.path}, "
            + "this user is not allowed to access this endpoint"
        )
        if check_browser_file_request(request):
            return HTMLResponse(
                content=(
                    "<h1>Access denied</h1>"
                    "<p>You do not have permission to access this file.</p>"
                ),
                status_code=403,
            )
        return Response(content="{}", status_code=403)
    response = await call_next(request)
    if token is not None:
        delete_worker_token(token)
    return response


def add_perseus_token_authentication(openapi_schema: dict[str, Any]) -> dict[str, Any]:
    """
    Add PERSEUS API-token authentication to the OpenAPI schema
    to Swagger UI show the Authorize button
    """
    openapi_schema.setdefault("components", {}).setdefault("securitySchemes", {})[
        PERSEUS_TOKEN_SECURITY_SCHEME_NAME
    ] = {
        "type": "apiKey",
        "in": "header",
        "name": "Perseus-Token",
        "description": (
            "PERSEUS API token. Paste only the token value, "
            "without Bearer or any other prefix."
        ),
    }

    openapi_schema["security"] = [{PERSEUS_TOKEN_SECURITY_SCHEME_NAME: []}]

    return openapi_schema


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

    openapi_schema = openapi(openapi_schema)
    openapi_schema = add_perseus_token_authentication(openapi_schema)

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = manipulate_openapi

app.include_router(account_requests_router)
app.include_router(andromeda_router)
app.include_router(version_router)
app.include_router(menu_router)
app.include_router(authentication_router)
app.include_router(states_router)
app.include_router(tickets_router)
app.include_router(system_status_router)
app.include_router(project_search_router)
app.include_router(workflow_manager_router)
app.include_router(service_catalog_router)
app.include_router(frontend_router)
app.include_router(services_router)
app.include_router(country_router)
app.include_router(file_router)

app.include_router(services_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
