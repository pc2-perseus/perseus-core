from typing import Any
from datetime import datetime

from perseus.datamanager import DatabaseManager, Project

from ..ReportingService import ReportingService


class ReportProjectsByScientificField(ReportingService):
    @classmethod
    def initialize(cls):
        ReportProjectsByScientificField.initialize_reporting_item(
            "Projects by scientific field",
            "This report returns the number of proposed projects, categorized by their scientific field."
            + " If a project has multiple scientific fields, it will be included in all of them.",
        )

    @classmethod
    def create_reporting_data(
        cls, start: str | None = None, end: str | None = None, **kwargs
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        all_projects = db_manager.get_items(Project)
        if all_projects is None:
            return {}

        data = {"scientific_disciplines": {}, "research_areas": {}}

        if start is not None:
            start = datetime.fromisoformat(start)
        if end is not None:
            end = datetime.fromisoformat(end)

        for project in all_projects:
            if (start is None or start <= project.start) and (
                end is None or end >= project.start
            ):
                scientific_disciplines = set()
                research_areas = set()
                for scientific_field in project.scientific_fields:
                    if scientific_field.scientific_discipline is not None:
                        scientific_disciplines.add(
                            scientific_field.scientific_discipline
                        )
                    if scientific_field.research_area is not None:
                        research_areas.add(scientific_field.research_area)
                for item in scientific_disciplines:
                    if item not in data["scientific_disciplines"]:
                        data["scientific_disciplines"][item] = 0
                    data["scientific_disciplines"][item] += 1
                for item in research_areas:
                    if item not in data["research_areas"]:
                        data["research_areas"][item] = 0
                    data["research_areas"][item] += 1

        data["scientific_disciplines"] = {
            k: v
            for k, v in sorted(
                data["scientific_disciplines"].items(), reverse=True, key=lambda x: x[1]
            )
        }
        data["research_areas"] = {
            k: v
            for k, v in sorted(
                data["research_areas"].items(), reverse=True, key=lambda x: x[1]
            )
        }

        return data

    @classmethod
    def create_reporting_markdown(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        tables = []

        if "scientific_disciplines" in data:
            table_str = "<table border='1' style='width: 100%'><thead><tr><th>Scientific discipline</th><th># of projects</th></tr><tbody>"
            for scientific_discipline, count in data["scientific_disciplines"].items():
                table_str += (
                    f"<tr><td>{scientific_discipline}</td><td>{count}</td></tr>"
                )
            table_str += "</tbody></table><br /><br />"
            tables.append(table_str)

        if "research_areas" in data:
            table_str = "<table border='1' style='width: 100%'><thead><tr><th>Research area</th><th># of projects</th></tr><tbody>"
            for research_area, count in data["research_areas"].items():
                table_str += f"<tr><td>{research_area}</td><td>{count}</td></tr>"
            table_str += "</tbody></table>"
            tables.append(table_str)

        return tables

    @classmethod
    def create_reporting_charts(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        if "research_areas" not in data or "scientific_disciplines" not in data:
            return []
        return [
            ReportProjectsByScientificField.create_pie_chart(
                labels=data["scientific_disciplines"].keys(),
                values=data["scientific_disciplines"].values(),
            ),
            ReportProjectsByScientificField.horizontal_bar_plot(
                labels=data["research_areas"].keys(),
                values=data["research_areas"].values(),
                labels_axis_name="Research area",
                values_axis_name="# of projects",
            ),
        ]
