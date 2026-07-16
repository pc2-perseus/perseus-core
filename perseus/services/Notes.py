from datetime import datetime, timezone
from typing import Any, Annotated
from fastapi import Cookie, HTTPException, status
from ldap3.utils.conv import escape_filter_chars
from re import findall

from perseus.datamanager import Notification
from perseus.datamanager.Notification import NotificationType
from perseus.security import CoreRoleName, get_token_username
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.datamanager import DatabaseManager, Project, UserSettingValue
from perseus.state_machine import Event
from perseus import config
from perseus.security.ldap import ldap_data
from perseus.logger import production_logger

from .BaseService import BaseService


class Notes(BaseService):
    @classmethod
    def initialize(cls):
        Notes.add_permission(CoreRoleName.OWNER)
        Notes.add_permission(CoreRoleName.FORMAL_REVIEWER)
        Notes.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        Notes.add_permission(CoreRoleName.REVIEW_MANAGER)
        Notes.add_permission(CoreRoleName.SUPPORT_L1)
        Notes.add_permission(CoreRoleName.SUPPORT_L2)
        Notes.add_permission(CoreRoleName.SUPPORT_L3)
        Notes.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        Notes.add_permission(CoreRoleName.CLUSTER_ADMIN)

        get_doc = EndpointDocumentation(
            "mention-user", "Get a list of usernames matching the entered user mention"
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "username",
                description="The username you want to mention",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        get_doc.add_response(
            200,
            "Matching usernames were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "items",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "username",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "displayName",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                        ],
                    ),
                ),
            ],
            {
                "items": [
                    {
                        "username": "mamu",
                        "displayName": "Max Mustermann",
                    }
                ]
            },
        )

        post_doc = EndpointDocumentation("add", "Add new note to project")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "note",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Project note was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        Notes.add_post_documentation(post_doc)
        Notes.add_get_documentation(get_doc)

    @classmethod
    def handle_get(
        cls, path: str, username: str | None = None, **kwargs
    ) -> dict[str, Any]:

        if path == "mention-user":
            if username is None:
                return {"result": False}

            # sanitize user input
            sanitized_user_string = escape_filter_chars(username, encoding="utf-8")
            # custom search filter with "*" wildcard
            _search_filter = config.LDAP_USER_FILTER.replace(
                "{username}", sanitized_user_string + "*"
            )
            search_filter = _search_filter
            if len(config.LDAP_ALLOWED_GROUPS) >= 1:
                inner_condition = search_filter[2:-1]
                _group_filter = "".join(
                    [
                        f"({config.LDAP_USER_GROUPS_ATTRIBUTE}={group})"
                        for group in config.LDAP_ALLOWED_GROUPS
                    ]
                )
                search_filter = f"(&{inner_condition}(|{_group_filter}))"

            data = ldap_data(search_filter, return_user_data=False, check_only=False)
            usernames = [
                {
                    "username": entry.entry_attributes_as_dict[
                        config.LDAP_USER_ATTRIBUTE
                    ][0],
                    "displayName": entry.entry_attributes_as_dict.get(
                        config.LDAP_USER_FULL_NAME_ATTRIBUTE,
                        [entry.entry_attributes_as_dict[config.LDAP_USER_ATTRIBUTE][0]],
                    )[0],
                }
                for entry in data
            ]

            return {"items": usernames}
        
        return {"items": []}

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_oid: str | None = None,
        note: str | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "add":
            if fastapi_session is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not resolve caller identity",
                )
            token_username = get_token_username(fastapi_session)
            if token_username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not resolve caller identity",
                )
            if project_oid is None or note is None:
                return {"result": False}
            db_manager = DatabaseManager()
            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"result": False}

            # Add notification if a user is mentioned
            mentions = findall(r"@(\w+)", note)
            if len(mentions) >= 1:

                project_link = (
                    f"{config.FRONTEND_URL}/ProjectSearch/{str(project.db_id)}"
                )

                for mention in mentions:
                    check_mail_notification = db_manager.get_item(
                        UserSettingValue,
                        search_filter={"setting_id": "NOTIFICATIONS", "user": mention},
                    )
                    if check_mail_notification is not None:
                        # only send a notification if the recipient has confirmed that they do want to receive notifications
                        if check_mail_notification.value is True:
                            user_mail = db_manager.get_item(
                                UserSettingValue,
                                search_filter={
                                    "setting_id": f"NOTIFICATIONS_{NotificationType.EMAIL.value}",
                                    "user": mention,
                                },
                            )

                            if not user_mail is None:
                                # add a notification object in the database for each mention
                                db_manager.add_item(
                                    Notification(
                                        title="You have been mentioned",
                                        content=f'The user {token_username} mentioned you in compute project <a href="{project_link}">#{project.source.foreign_id} ({project.source.name})</a>.<br/><br/>Note:<br/>{note}<br/><br/><a href="{project_link}">View project in PERSEUS</a>',
                                        notification_type=NotificationType.EMAIL,
                                        to=user_mail.value,
                                        send_at=datetime.now(tz=timezone.utc),
                                    )
                                )
                                production_logger.info(
                                    f"[Project Notes] The user {mention} has been mention on project {str(project.db_id)} by {token_username}"
                                )
                            else:
                                production_logger.error(
                                    f"[Project Notes] Could not notify user {mention} because no email address was provided!"
                                )

            project.state_machine.add_event(
                Event("NOTE", value="NOTE", comment=note, by=token_username)
            )
            return {"result": db_manager.add_item(project) is not None}
        return {"result": False}
