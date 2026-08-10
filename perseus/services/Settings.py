from typing import Any, Annotated
from fastapi import Cookie, HTTPException, status

from perseus.datamanager import DatabaseManager, UserSettingValue, UserSetting
from perseus.security import CoreRoleName, get_token_username
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class Settings(BaseService):
    @classmethod
    def initialize(cls):
        for role in CoreRoleName:
            Settings.add_permission(role)
        Settings.add_frontend_menu_item("Settings", "Settings")

        get_doc = EndpointDocumentation("items", "Get all user setting items")
        get_doc.add_response(
            200,
            "User setting items were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "items",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=UserSetting.openapi_documentation_property(),
                ),
            ],
            {
                "items": [
                    {
                        "_id": "6734d43d7e7bae7cff90bd36",
                        "setting_id": "NOTIFICATIONS",
                        "name": "Allow notifications",
                        "form_element": {
                            "type": "checkbox",
                            "id": "NOTIFICATIONS",
                            "label": "Allow notifications",
                            "value": True,
                        },
                    },
                    {
                        "_id": "6734d43d7e7bae7cff90bd38",
                        "setting_id": "NOTIFICATIONS_EMAIL",
                        "name": "Email for notifications",
                        "form_element": {
                            "type": "email",
                            "id": "NOTIFICATIONS_EMAIL",
                            "label": "Email for notifications",
                            "visibility": [{"expressions": ["{{[NOTIFICATIONS]}}"]}],
                            "value": "example@mail.upb.de",
                        },
                    },
                ],
            },
        )

        post_doc = EndpointDocumentation("save", "Save updated settings")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
        )
        post_doc.add_response(
            200,
            "Settings were saved successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        Settings.add_get_documentation(get_doc)
        Settings.add_post_documentation(
            post_doc,
            "Save updated settings. The body is a dynamic mapping of {setting_id: value} pairs - each key is a setting_id (as registered via add_user_setting) and the value is the new value for that setting.",
        )

    @classmethod
    def handle_get(
        cls,
        path: str,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "items":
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
            db_manager = DatabaseManager()
            settings = db_manager.get_items(UserSetting)
            settings_values = db_manager.get_items(
                UserSettingValue, {"user": token_username}
            )
            if settings is None or settings_values is None:
                return {"items": []}
            items = []
            for setting in settings:
                setting_dict = setting.db_repr()
                setting_dict["_id"] = str(setting.db_id)
                del setting_dict["files"]
                del setting_dict["file_tags"]
                values = [
                    s.value
                    for s in settings_values
                    if s.setting_id == setting.setting_id
                ]
                setting_dict["form_element"]["value"] = (
                    values[0] if len(values) > 0 else None
                )
                items.append(setting_dict)
            return {"items": items}
        return {"items": []}

    @classmethod
    def handle_post(
        cls,
        path: str,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "save":
            db_manager = DatabaseManager()
            token_username = get_token_username(fastapi_session)
            if token_username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not resolve caller identity",
                )
            user_settings = db_manager.get_items(
                UserSettingValue, {"user": token_username}
            )
            if user_settings is None:
                return {"result": False}

            all_settings = db_manager.get_items(UserSetting)
            if all_settings is None:
                return {"result": False}

            user_settings_dict = {}
            for user_setting in user_settings:
                user_settings_dict[user_setting.setting_id] = user_setting
            for setting in all_settings:
                if setting.setting_id not in user_settings_dict:
                    user_settings_dict[setting.setting_id] = UserSettingValue(
                        setting_id=setting.setting_id, user=token_username, value=None
                    )
            result = True
            for entry in kwargs:  # pylint: disable=C0206
                if entry in user_settings_dict:
                    user_settings_dict[entry].value = kwargs[entry]
                    if db_manager.add_item(user_settings_dict[entry]) is None:
                        result = False
            return {"result": result}

        return {"result": False}
