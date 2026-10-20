from datetime import datetime, timedelta, timezone
from typing import Annotated

from perseus.security import get_user_roles

import jwt
from fastapi import APIRouter, Body, Cookie, Header, Response, status

from perseus.config import CROSS_SITE_COOKIES, LDAP_USER_FILTER
from perseus.datamanager import ActiveSession, DatabaseManager
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.logger import production_logger
from perseus.security import (
    get_private_key,
    get_public_key,
    get_token_expiration,
    get_token_username,
)
from perseus.security.ldap import ldap_authenticate, ldap_data

authentication_router: APIRouter = APIRouter()

login_documentation = EndpointDocumentation("/login", "Login into PERSEUS")

login_documentation.request_body = EndpointDocumentationProperty(
    "body",
    EndpointDocumentationPropertyType.OBJECT,
    properties=[
        EndpointDocumentationProperty(
            "username", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty(
            "password", EndpointDocumentationPropertyType.STRING
        ),
    ],
)

login_documentation.add_response(status.HTTP_200_OK, "Authentication successful")
login_documentation.add_response(status.HTTP_401_UNAUTHORIZED, "Wrong credentials")


@authentication_router.post(
    "/login", tags=["Authentication"], openapi_extra=login_documentation.to_openapi()
)
async def login(
    username: Annotated[str, Body()],
    password: Annotated[str, Body()],
    response: Response,
):
    """
    Provides the login functionality.
    """
    if ldap_authenticate(username, password):  # pragma: no cover
        tomorrow = datetime.now(tz=timezone.utc) + timedelta(days=1)
        token_dict: dict = {
            "user": username,
            "exp": datetime(
                year=tomorrow.year,
                month=tomorrow.month,
                day=tomorrow.day,
                hour=3,
                minute=0,
                tzinfo=timezone.utc,
            ),
            "nbf": datetime.now(tz=timezone.utc),
        }
        jwt_token: str = jwt.encode(token_dict, get_private_key(), algorithm="RS256")
        response.set_cookie(
            key="session",
            value=jwt_token,
            secure=True,
            httponly=True,
            expires=token_dict["exp"],
            samesite="none" if CROSS_SITE_COOKIES else "lax",
        )
        db_manager = DatabaseManager()
        db_manager.add_item(
            ActiveSession(
                username=username,
                expires=datetime(
                    year=tomorrow.year,
                    month=tomorrow.month,
                    day=tomorrow.day,
                    hour=3,
                    minute=0,
                    tzinfo=timezone.utc,
                ),
                is_api_token=False,
                blocked=False,
            )
        )
        production_logger.info("Successful login for user %s", username)
    else:
        response.delete_cookie(key="session")
        response.status_code = status.HTTP_401_UNAUTHORIZED
    return {}


logout_documentation = EndpointDocumentation("/logout", "Logout from PERSEUS")
logout_documentation.add_response(status.HTTP_200_OK, "Logout successful")


@authentication_router.post(
    "/logout", tags=["Authentication"], openapi_extra=logout_documentation.to_openapi()
)
async def logout(response: Response, session: Annotated[str | None, Cookie()] = None):
    """
    Provides the logout functionality.
    """
    token_username = get_token_username(session) if session is not None else None
    response.delete_cookie(key="session", secure=True, httponly=True, samesite="none")
    if token_username is not None:
        db_manager = DatabaseManager()
        all_sessions = db_manager.get_items(ActiveSession)
        for user_session in all_sessions:
            if user_session.username == token_username:
                user_session.expires = datetime.now(tz=timezone.utc)
                db_manager.add_item(user_session)
                return {}
    return {}


validate_documentation = EndpointDocumentation(
    "/validate", "Validate if a user is currently logged in"
)
validate_documentation.add_response(
    status.HTTP_200_OK,
    "A user is logged in",
    [
        EndpointDocumentationProperty(
            "username", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty("name", EndpointDocumentationPropertyType.STRING),
        EndpointDocumentationProperty(
            "mail_address", EndpointDocumentationPropertyType.STRING
        ),
        EndpointDocumentationProperty(
            "expires", EndpointDocumentationPropertyType.STRING
        ),
    ],
    {
        "username": "example_user",
        "name": "John Doe",
        "mail_address": "example@mail.com",
        "expires": "2023-08-31T00:00:00+00:00",
    },
)


@authentication_router.get(
    "/validate",
    tags=["Authentication"],
    openapi_extra=validate_documentation.to_openapi(),
)
async def validate(
    response: Response,
    session: Annotated[str | None, Cookie()] = None,
    perseus_token: Annotated[str | None, Header()] = None,
):
    """
    Checks if there is a session for the requesting user and if it is valid.
    """
    if perseus_token is not None:
        token_username = get_token_username(perseus_token)
        expiration_date = get_token_expiration(perseus_token)
        if token_username is not None and expiration_date is not None:
            try:
                return {
                    "username": token_username,
                    "name": token_username,
                    "mail_address": "",
                    "expires": expiration_date.isoformat(),
                    "roles": get_user_roles(token_username),
                }
            except KeyError:
                pass
    elif session is not None:
        token_username = get_token_username(session)
        expiration_date = get_token_expiration(session)
        if token_username is not None and expiration_date is not None:
            _search_filter = LDAP_USER_FILTER.replace("{username}", token_username)
            user_data = ldap_data(_search_filter, True, False)
            try:
                return {
                    "username": user_data["username"],
                    "name": user_data["common_name"],
                    "mail_address": user_data["mail_address"],
                    "expires": expiration_date.isoformat(),
                    "roles": get_user_roles(token_username),
                }
            except KeyError:
                pass

    response.status_code = status.HTTP_401_UNAUTHORIZED
    return {}


public_key_documentation = EndpointDocumentation(
    "/public-key", "Returns the RSA public key"
)

public_key_documentation.add_response(
    status.HTTP_200_OK,
    "Successful request",
    [
        EndpointDocumentationProperty(
            "public_key", EndpointDocumentationPropertyType.STRING
        )
    ],
    {"public_key": "-----BEGIN PUBLIC KEY----- ... -----END PUBLIC KEY-----"},
)


@authentication_router.get(
    "/public-key",
    tags=["Authentication"],
    openapi_extra=public_key_documentation.to_openapi(),
)
async def public_key():
    """
    Returns the RSA public key that PERSEUS uses to validate the authentication token.
    """
    return {"public_key": get_public_key()}
