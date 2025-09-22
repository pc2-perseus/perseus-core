# pylint: disable=R0401
from typing import Any
from itertools import groupby
import inspect

from perseus.security import CoreRoleName
from perseus.datamanager import DatabaseManager, Project
import perseus.states
from perseus.documentation import EndpointDocumentation

from .BaseService import BaseService


class DataExport(BaseService):
    @classmethod
    def initialize(cls):
        DataExport.add_permission(CoreRoleName.OWNER)
        DataExport.add_permission(CoreRoleName.REPORTING_MANAGER)
        DataExport.add_frontend_menu_item("Data Export", "FileDownload")

        get_doc = EndpointDocumentation("options", "Fetch options for data export")
        get_doc.add_response(200, "Action was completed", [], {})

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
        return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_types: list[str] | None = None,
        calls: list[str] | None = None,
        states: list[str] | None = None,
        **kwargs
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
        return {}
