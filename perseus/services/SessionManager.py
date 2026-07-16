from typing import Any, Annotated
from fastapi import Cookie, HTTPException, status
from datetime import datetime, timezone, timedelta
import jwt

from perseus.security import CoreRoleName, get_private_key, get_token_username
from perseus.datamanager import DatabaseManager, ActiveSession
from perseus.security.ldap import ldap_data
from perseus.utils import add_cronjob, add_notification
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.config import SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS, LDAP_USER_FILTER

from .BaseService import BaseService


class SessionManager(BaseService):
    @classmethod
    def initialize(cls):
        SessionManager.add_permission(CoreRoleName.OWNER)
        SessionManager.add_permission(CoreRoleName.SECURITY_MANAGER)
        SessionManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        SessionManager.add_frontend_menu_item("Session Manager", "LockClock")

        get_doc = EndpointDocumentation("sessions", "Get all open sessions")
        get_doc.add_response(
            200,
            "Sessions were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "sessions",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "username",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "expires", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "is_api_token",
                                EndpointDocumentationPropertyType.BOOLEAN,
                            ),
                            EndpointDocumentationProperty(
                                "blocked",
                                EndpointDocumentationPropertyType.BOOLEAN,
                            ),
                            EndpointDocumentationProperty(
                                "api_permissions",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "http_method",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "endpoint",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            {
                "sessions": [
                    {
                        "_id": "6735bbbe7e7bae7cff90c8ee",
                        "username": "example",
                        "expires": "2024-11-15T03:00:00+00:00",
                        "is_api_token": False,
                        "blocked": False,
                        "api_permissions": [],
                    },
                    {
                        "_id": "6735bee17e7bae7cff90c956",
                        "username": "my_token",
                        "expires": "2024-11-15T03:00:00+00:00",
                        "is_api_token": True,
                        "blocked": False,
                        "api_permissions": [
                            {
                                "http_method": "GET",
                                "endpoint": "/services/SessionManager/*",
                            }
                        ],
                    },
                ]
            },
        )

        post_doc_block = EndpointDocumentation(
            "block",
            "Block a session",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "session_id",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ],
            ),
        )
        post_doc_block.add_response(
            200,
            "Session blocked successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_doc_unblock = EndpointDocumentation(
            "unblock",
            "Unblock a session",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "session_id",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ],
            ),
        )
        post_doc_unblock.add_response(
            200,
            "Session unblocked successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_doc_token = EndpointDocumentation(
            "token",
            "Create a new API token",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "token_name",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                    EndpointDocumentationProperty(
                        "token_expires",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                    EndpointDocumentationProperty(
                        "token_permissions",
                        EndpointDocumentationPropertyType.ARRAY,
                        items=EndpointDocumentationProperty(
                            "items",
                            EndpointDocumentationPropertyType.OBJECT,
                            properties=[
                                EndpointDocumentationProperty(
                                    "http_method",
                                    EndpointDocumentationPropertyType.STRING,
                                ),
                                EndpointDocumentationProperty(
                                    "endpoint",
                                    EndpointDocumentationPropertyType.STRING,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
        post_doc_token.add_response(
            200,
            "API token created successfully",
            [
                EndpointDocumentationProperty(
                    "token",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "result",
                    EndpointDocumentationPropertyType.BOOLEAN,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
            {"token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyIjoiZXhhbXBsZ..."},
        )

        SessionManager.add_get_documentation(get_doc)
        SessionManager.add_post_documentation(post_doc_block)
        SessionManager.add_post_documentation(post_doc_unblock)
        SessionManager.add_post_documentation(post_doc_token)

        def session_cleanup():
            db_manager = DatabaseManager()
            sessions = db_manager.get_items(ActiveSession)
            if sessions is not None:
                for session in sessions:
                    if session.expires < datetime.now(tz=timezone.utc):
                        db_manager.delete_item(session)

        add_cronjob(session_cleanup, "*/5 * * * *")

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "sessions":
            db_manager = DatabaseManager()
            sessions = db_manager.get_items(ActiveSession)
            result = []

            for session in sessions:
                session_dict = session.db_repr()
                session_dict["_id"] = str(session_dict["_id"])
                del session_dict["files"]
                del session_dict["file_tags"]
                session_dict["api_permissions"] = [
                    {"http_method": entry[0], "endpoint": entry[1]}
                    for entry in session.api_permissions
                ]
                result.append(session_dict)

            return {"sessions": result}
        return {}

    @classmethod
    def verify_token_name(cls, token_name: str, username: str) -> bool:
        """
        Verifies the token name. Rule: An exisiting username should not equal a token name

        :param token_name: The name of the new token
        :type token_name: str
        :param username: The name of the user which requested a new token
        :type username: str
        :return: Return True, if the token name is valid. False otherwise
        :rtype: dict
        """

        #  check whether token name equals username
        if token_name == username:
            return False

        # check whether LDAP knows the user
        _search_filter = LDAP_USER_FILTER.replace("{username}", token_name)
        check_user = ldap_data(_search_filter, check_only=True)
        if check_user is True:
            return False

        return True

    @classmethod
    def handle_post(
        cls,
        path: str,
        session_id: str | None = None,
        token_name: str | None = None,
        token_expires: str | None = None,
        token_permissions: list[dict] | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0913,R0917
        if path == "block":
            db_manager = DatabaseManager()
            sessions = db_manager.get_items(ActiveSession)
            for session in sessions:
                if str(session.db_id) == session_id:
                    session.blocked = True
                    oid = db_manager.add_item(session)
                    return {"result": oid is not None}
        elif path == "unblock":
            db_manager = DatabaseManager()
            sessions = db_manager.get_items(ActiveSession)
            for session in sessions:
                if str(session.db_id) == session_id:
                    session.blocked = False
                    db_manager.add_item(session)
                    oid = db_manager.add_item(session)
                    return {"result": oid is not None}
        elif path == "token":
            token_dict: dict = {
                "user": token_name,
                "exp": datetime.fromisoformat(token_expires),
                "nbf": datetime.now(tz=timezone.utc),
            }

            jwt_token: str = jwt.encode(
                token_dict, get_private_key(), algorithm="RS256"
            )
            if fastapi_session is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not resolve caller identity",
                )
            requested_by = get_token_username(fastapi_session)
            if requested_by is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not resolve caller identity",
                )

            verified_token = SessionManager.verify_token_name(token_name, requested_by)
            if verified_token is False:
                # TODO: return status and reason
                return {
                    "token": "Cannot create token. Please enter a valid token name."
                }

            db_manager = DatabaseManager()
            db_manager.add_item(
                ActiveSession(
                    username=token_name,
                    expires=datetime.fromisoformat(token_expires),
                    is_api_token=True,
                    blocked=False,
                    api_permissions=[
                        (entry["http_method"], entry["endpoint"])
                        for entry in token_permissions
                    ],
                )
            )
            add_notification(
                CoreRoleName.OWNER,
                f"Token {token_name} expires soon",
                f"Please note that the token {token_name} will expire on {token_expires}.",
                send_at=(
                    datetime.fromisoformat(token_expires)
                    - timedelta(days=SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS)
                ),
            )
            add_notification(
                CoreRoleName.SECURITY_MANAGER,
                f"Token {token_name} expires soon",
                f"Please note that the token {token_name} will expire on {token_expires}.",
                send_at=(
                    datetime.fromisoformat(token_expires)
                    - timedelta(days=SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS)
                ),
            )
            add_notification(
                CoreRoleName.CLUSTER_ADMIN,
                f"Token {token_name} expires soon",
                f"Please note that the token {token_name} will expire on {token_expires}.",
                send_at=(
                    datetime.fromisoformat(token_expires)
                    - timedelta(days=SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS)
                ),
            )
            return {"token": jwt_token}
        return {"result": False}
