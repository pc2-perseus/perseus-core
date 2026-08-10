# pylint: disable=R0401
from typing import Any
from itertools import groupby
import inspect

from perseus.security import CoreRoleName
from perseus.datamanager import DatabaseManager, Project
import perseus.states
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class DataExport(BaseService):
    @classmethod
    def initialize(cls):
        DataExport.add_permission(CoreRoleName.OWNER)
        DataExport.add_permission(CoreRoleName.REPORTING_MANAGER)
        DataExport.add_frontend_menu_item("Data Export", "FileDownload")

        get_doc = EndpointDocumentation("options", "Fetch options for data export")
        get_doc.add_response(
            200,
            "Data export options were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "project_types",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "calls",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "states",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
            ],
            {
                "project_types": ["Research", "Teaching"],
                "calls": ["NHR", "DFG"],
                "states": ["APPROVED", "SUBMITTED"],
            },
        )
        DataExport.add_get_documentation(get_doc)

        post_doc = EndpointDocumentation("export", "Export projects by filter criteria")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_types",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "calls",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "states",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Projects were exported successfully",
            [
                EndpointDocumentationProperty(
                    "projects",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Project.openapi_documentation_property(),
                )
            ],
            {
                "projects": [
                    {
                        "_id": "6735c0d3594ba1e5b022def0",
                        "title": "Example Project",
                        "project_type": "Research",
                        "call": "DFG",
                    }
                ]
            },
        )
        DataExport.add_post_documentation(post_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "options":
            response_dict: dict[str, Any] = {}
            projects = db_manager.get_items(Project)

            response_dict["project_types"] = sorted(
                {
                    k
                    for k, v in groupby(
                        projects, key=lambda project: project.project_type
                    )
                }
            )
            response_dict["calls"] = sorted(
                {
                    k
                    for k, v in groupby(
                        [p for p in projects if p.call is not None],
                        key=lambda project: project.call,
                    )
                }
            )

            response_dict["states"] = set()

            for item in inspect.getmembers(perseus.states, inspect.isclass):
                if (
                    issubclass(item[1], perseus.states.BaseState)
                    and not item[0] == perseus.states.BaseState.__name__
                ):
                    response_dict["states"].add(item[0])

            response_dict["states"] = sorted(response_dict["states"])

            return response_dict
        return {"items": []}

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_types: list[str] | None = None,
        calls: list[str] | None = None,
        states: list[str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "export":
            filter_dict = {}
            if project_types is not None:
                filter_dict["project_type"] = {"$in": project_types}
            if calls is not None:
                filter_dict["call"] = {"$in": calls}
            projects = db_manager.get_items(Project, filter_dict)
            results = []
            for project in projects:
                if states is None or (
                    states is not None
                    and set(project.state_machine.current_states()) & set(states)
                ):
                    p_dict = project.db_repr().copy()
                    p_dict["_id"] = str(project.db_id)
                    for k, v in p_dict["files"].items():
                        p_dict["files"][k] = str(v)
                    results.append(p_dict)
            return {"projects": results}
        return {"projects": []}
