import inspect
from typing import Any

from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.datamanager import DatabaseManager, FrontendConfiguration, Project

from .BaseService import BaseService
import perseus.states.custom


class FrontendConfigurationManager(BaseService):
    @classmethod
    def initialize(cls):
        FrontendConfigurationManager.add_permission(CoreRoleName.OWNER)
        FrontendConfigurationManager.add_frontend_menu_item(
            "Frontend Configuration", "DesignServices"
        )

        db_manager = DatabaseManager()

        states = [
            "MANUAL_CHANGE",
            "RESOURCE_CHANGE",
            "NOTE",
            "FILE_UPLOAD",
            "DataDeletionManager",
        ]
        state_colors = {
            "MANUAL_CHANGE": "#FF7F50",
            "RESOURCE_CHANGE": "#FF7F50",
            "NOTE": "#e57373",
            "FILE_UPLOAD": "#A9A9A9",
            "DataDeletionManager": "#8B0000",
        }
        state_names = {
            "MANUAL_CHANGE": "Manual Change",
            "RESOURCE_CHANGE": "Resource Change",
            "NOTE": "Note",
            "FILE_UPLOAD": "File Upload",
            "DataDeletionManager": "Automatic data deletion",
        }

        for item in inspect.getmembers(perseus.states, inspect.isclass):
            if (
                issubclass(item[1], perseus.states.BaseState)
                and item[0] != "BaseState"
                and item[0] != "PushState"
            ):
                states.append(item[0])
        project_types = db_manager.get_distinct_values(
            Project, "project_type", str, allow_none=False
        )

        config = db_manager.get_item(FrontendConfiguration)

        if config is None:
            db_manager.add_item(
                FrontendConfiguration(
                    project_type_colors={pt: None for pt in project_types},
                    state_event_colors={
                        s: state_colors[s] if s in state_colors else None
                        for s in states
                    },
                    state_event_names={
                        s: state_names[s] if s in state_names else None for s in states
                    },
                )
            )
        else:
            for project_type in project_types:
                if project_type not in config.project_type_colors:
                    config.project_type_colors[project_type] = None
            for state in states:
                if state not in config.state_event_colors:
                    config.state_event_colors[state] = (
                        state_colors[state] if state in state_colors else None
                    )
                if state not in config.state_event_names:
                    config.state_event_names[state] = (
                        state_names[state] if state in state_names else None
                    )
            db_manager.add_item(config)

        get_doc = EndpointDocumentation(
            "config", "Get the current frontend configuration"
        )
        get_doc.add_response(
            200,
            "Frontend configuration was retrieved successfully",
            [
                FrontendConfiguration.openapi_documentation_property(
                    property_name="configuration"
                )
            ],
            {
                "configuration": {
                    "_id": "123abc",
                    "files": {},
                    "file_tags": {},
                    "project_type_colors": {
                        "large": "#ff9400",
                        "special": None,
                        "normal": "#ff587b",
                        "small": None,
                        "test": "#7e6cff",
                        "starter": None,
                    },
                    "state_event_colors": {
                        "MANUAL_CHANGE": "#FF7F50",
                        "RESOURCE_CHANGE": "#FF7F50",
                        "NOTE": "#e57373",
                        "FILE_UPLOAD": "#A9A9A9",
                        "DataDeletionManager": "#8B0000",
                        "Archive": None,
                        "ComputeProjectRunning": "#27ff40",
                        "InitialState": "#ff002b",
                    },
                    "state_event_names": {
                        "MANUAL_CHANGE": "Manual Change",
                        "RESOURCE_CHANGE": "Resource Change",
                        "NOTE": "Note",
                        "FILE_UPLOAD": "File Upload",
                        "DataDeletionManager": "Automatic data deletion",
                        "Archive": None,
                        "ComputeProjectRunning": "Compute Project Run",
                        "InitialState": "Init",
                    },
                }
            },
        )

        post_doc = EndpointDocumentation(
            "update",
            "Update the frontend configuration",
            EndpointDocumentationProperty(
                "payload",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "project_type_colors", EndpointDocumentationPropertyType.OBJECT
                    ),
                    EndpointDocumentationProperty(
                        "state_event_colors", EndpointDocumentationPropertyType.OBJECT
                    ),
                    EndpointDocumentationProperty(
                        "state_event_names",
                        EndpointDocumentationPropertyType.OBJECT,
                    ),
                ],
            ),
        )
        post_doc.add_response(
            200,
            "Frontend configuration was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        FrontendConfigurationManager.add_get_documentation(get_doc)
        FrontendConfigurationManager.add_post_documentation(post_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        configuration = db_manager.get_item(FrontendConfiguration)
        return {
            "configuration": (
                configuration.json_repr() if configuration is not None else None
            )
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_type_colors: dict[str, str] | None = None,
        state_event_colors: dict[str, str] | None = None,
        state_event_names: dict[str, str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        configuration = db_manager.get_item(FrontendConfiguration)
        if configuration is None:
            return {"result": False}
        if project_type_colors is not None:
            configuration.project_type_colors = project_type_colors
        if state_event_colors is not None:
            configuration.state_event_colors = state_event_colors
        if state_event_names is not None:
            configuration.state_event_names = state_event_names
        return {"result": db_manager.add_item(configuration) is not None}
