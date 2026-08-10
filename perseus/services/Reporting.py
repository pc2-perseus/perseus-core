from typing import Any
from datetime import datetime, timedelta

from perseus.datamanager import (
    DatabaseManager,
    Project,
    Resource,
    ReportingItem,
    Cluster,
    Role,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService


class Reporting(BaseService):
    @classmethod
    def add_permission(cls, role: CoreRoleName | str) -> bool:
        db_manager = DatabaseManager()
        role = db_manager.get_item(
            Role,
            search_filter={
                "name": role.value if isinstance(role, CoreRoleName) else role
            },
        )
        if role is None:
            return False
        role.add_permission("GET", f"/service/{cls.__name__}/*")
        role.add_permission("GET", "/reporting/*")
        role.add_permission("POST", f"/service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/service/{cls.__name__}/*")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def initialize(cls):
        Reporting.add_permission(CoreRoleName.OWNER)
        Reporting.add_permission(CoreRoleName.REPORTING_MANAGER)
        Reporting.add_frontend_menu_item("Reporting", "Summarize")

        get_list_doc = EndpointDocumentation(
            "list", "Get all available reporting items"
        )
        get_list_doc.add_response(
            200,
            "Reporting items were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "items",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "_id",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "registered_service",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "description",
                                EndpointDocumentationPropertyType.STRING,
                                EndpointDocumentationPropertyType.NULL,
                            ),
                            EndpointDocumentationProperty(
                                "allow_single_project",
                                EndpointDocumentationPropertyType.BOOLEAN,
                            ),
                            EndpointDocumentationProperty(
                                "allow_time_frame",
                                EndpointDocumentationPropertyType.BOOLEAN,
                            ),
                        ],
                    ),
                )
            ],
            {
                "items": [
                    {
                        "_id": "6734a385088ed7cad3c386f7",
                        "name": "Resource Granted Report",
                        "registered_service": "Reporting",
                        "description": "Granted resources over time",
                        "allow_single_project": False,
                        "allow_time_frame": True,
                    }
                ]
            },
        )

        Reporting.add_get_documentation(get_list_doc)

    @classmethod
    def resource_granted_report(cls, start: str | None = None, end: str | None = None):
        db_manager = DatabaseManager()
        all_projects = db_manager.get_items(Project)
        all_resources = db_manager.get_items(Resource)
        all_clusters = db_manager.get_items(Cluster)

        if all_projects is None or all_resources is None or all_clusters is None:
            return

        graph_start = datetime.fromisoformat(start) if start is not None else None
        graph_end = datetime.fromisoformat(end) if end is not None else None

        if start is None or end is None:
            for project in all_projects:
                if start is None and (
                    graph_start is None or graph_start > project.start
                ):
                    graph_start = project.start
                if end is None and (graph_end is None or graph_end < project.end):
                    graph_end = project.end

        days = []

        moving_datetime = datetime.fromisoformat(graph_start.isoformat())
        while moving_datetime <= graph_end:
            days.append({"date": moving_datetime, "resources": {}})
            moving_datetime += timedelta(days=1)

        for project in all_projects:
            for day in days:
                if project.start <= day["date"] <= project.end:
                    for resource_value in project.granted_resources:
                        if resource_value.start <= day["date"] <= resource_value.end:
                            if resource_value.resource_id not in day["resources"]:
                                day["resources"][resource_value.resource_id] = 0
                            day["resources"][resource_value.resource_id] += (
                                resource_value.value
                            )

        for day in days:
            for resource in all_resources:
                if resource.id not in day["resources"]:
                    day["resources"][resource.id] = 0

        for resource in all_resources:
            matching_cluster = [
                cluster for cluster in all_clusters if cluster.id == resource.cluster_id
            ][0]
            unit = (
                f" ({resource.display_unit})"
                if resource.display_unit is not None
                else ""
            )
            Reporting.create_line_diagram(
                x=[day["date"] for day in days],
                y=[
                    day["resources"][resource.id] / resource.display_unit_factor
                    for day in days
                ],
                x_name="Date",
                y_name=f"{matching_cluster.name}, {resource.name}{unit}",
            )

    @classmethod
    def handle_get(
        cls,
        path: str,
        start: str | None = None,
        end: str | None = None,
        project_oid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if path == "list":
            all_items = db_manager.get_items(ReportingItem)
            return {
                "items": (
                    [item.json_repr() for item in all_items]
                    if all_items is not None
                    else []
                )
            }

        return {"items": []}
