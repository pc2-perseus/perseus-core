"""
Report to retrieve a list of events that were triggered in PERSEUS.
Created by: Paderborn Center for Parallel Computing (PC2)
Created for version: 0.9.0
"""

from typing import Any
from datetime import datetime

from perseus.datamanager import DatabaseManager, Project, FrontendConfiguration

from ..ReportingService import ReportingService


class ReportEventsTriggered(ReportingService):
    @classmethod
    def initialize(cls):
        ReportEventsTriggered.initialize_reporting_item(
            "Triggered events",
            "This report returns the events triggered by users and PERSEUS on projects.",
        )

    @classmethod
    def create_reporting_data(
        cls, start: str | None = None, end: str | None = None, **kwargs
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        all_projects = db_manager.get_items(Project)
        if all_projects is None:
            return {}

        data = {"projects": []}

        if start is not None:
            start = datetime.fromisoformat(start)
        if end is not None:
            end = datetime.fromisoformat(end)

        for project in all_projects:
            events = [
                event
                for event in project.state_machine.events
                if (start is None or datetime.fromisoformat(event.occurred) >= start)
                and (end is None or datetime.fromisoformat(event.occurred) <= end)
            ]
            if len(events) > 0:
                data["projects"].append(
                    {
                        "_id": str(project.db_id),
                        "abbreviation": project.abbreviation,
                        "title": project.title,
                        "source_name": (
                            project.source.name if project.source is not None else None
                        ),
                        "source_foreign_id": (
                            project.source.foreign_id
                            if project.source is not None
                            else None
                        ),
                        "events": events,
                    }
                )
        return data

    @classmethod
    def create_reporting_markdown(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        if "projects" not in data:
            return []

        db_manager = DatabaseManager()
        frontend_config = db_manager.get_item(FrontendConfiguration)

        elements = []

        for item in data["projects"]:
            title = (
                item["abbreviation"]
                if item["abbreviation"] is not None and len(item["abbreviation"]) > 0
                else item["title"]
            )
            if (
                item["source_name"] is not None
                and item["source_foreign_id"] is not None
            ):
                title += f" #{item['source_foreign_id']} ({item['source_name']})"
            new_element = f"<table border='1' style='width: 100%'><thead><tr><th colspan='2' style='text-align: left'>{title}</th></tr><tr><th style='width: 30%'>State</th><th>Comment</th></tr></thead><tbody>"
            for event in item["events"]:
                new_element += f"<tr><td>{frontend_config.state_event_names[event.state_id] if event.state_id in frontend_config.state_event_names and frontend_config.state_event_names[event.state_id] is not None else event.state_id}</td><td>{event.comment}</td></tr>"
            new_element += "</tbody></table>\n<br /><br />\n"
            elements.append(new_element)

        return elements

    @classmethod
    def create_reporting_charts(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        if "projects" not in data:
            return []

        event_types = {}
        for project in data["projects"]:
            for event in project["events"]:
                if event.state_id not in event_types:
                    event_types[event.state_id] = 0
                event_types[event.state_id] += 1

        event_types["Other"] = 0
        for event_type, count in event_types.items():
            if count / sum(event_types.values()) < 0.03:
                event_types["Other"] += count
                event_types[event_type] = 0

        db_manager = DatabaseManager()
        frontend_config = db_manager.get_item(FrontendConfiguration)

        event_types = {
            (
                frontend_config.state_event_names[e]
                if e in frontend_config.state_event_names
                and frontend_config.state_event_names[e] is not None
                else e
            ): v
            for e, v in event_types.items()
            if v > 0
        }

        data["days"] = {}
        for project in data["projects"]:
            for event in project["events"]:
                day = (
                    datetime.fromisoformat(event.occurred)
                    .replace(second=0, minute=0, hour=0, microsecond=0)
                    .isoformat()
                )

                if day not in data["days"]:
                    data["days"][day] = 0
                data["days"][day] += 1

        days = ReportEventsTriggered.get_days(start, end)
        for day in days:
            day["data"] = (
                data["days"][day["date"].isoformat()]
                if day["date"].isoformat() in data["days"]
                else 0
            )

        return [
            ReportEventsTriggered.create_pie_chart(
                labels=list(event_types.keys()),
                values=list(event_types.values()),
            ),
            ReportEventsTriggered.create_line_diagram(
                labels=[day["date"] for day in days],
                values=[day["data"] for day in days],
                labels_axis_name="Date",
                values_axis_name=f"Events",
            ),
        ]
