from typing import Any

from perseus.datamanager import DatabaseManager, Project

from ..ReportingService import ReportingService


class ReportProposedProjects(ReportingService):
    @classmethod
    def initialize(cls):
        ReportProposedProjects.initialize_reporting_item(
            "Total number of projects",
            "This report returns the number of projects according to their start and end date."
            + " It includes all proposals, independent from state or if they are active.",
        )

    @classmethod
    def create_reporting_data(
        cls, start: str | None = None, end: str | None = None, **kwargs
    ) -> dict[str, Any]:
        days = ReportProposedProjects.get_days(start, end)

        db_manager = DatabaseManager()
        all_projects = db_manager.get_items(Project)
        if all_projects is None:
            return {}

        for project in all_projects:
            for day in days:
                if project.start <= day["date"] <= project.end:
                    if day["data"] is None:
                        day["data"] = 0
                    day["data"] += 1

        return {"days": days}

    @classmethod
    def create_reporting_markdown(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        if "days" not in data:
            return []

        table: list[tuple[str, str, int]] = []
        for day in data["days"]:
            if len(table) == 0:
                table.append((day["date"].strftime("%d.%m.%Y"), "", day["data"]))
            elif table[-1][2] != day["data"]:
                table[-1] = (
                    table[-1][0],
                    day["date"].strftime("%d.%m.%Y"),
                    table[-1][2],
                )
                table.append((day["date"].strftime("%d.%m.%Y"), "", day["data"]))

        if len(table[-1][1]) == 0:
            table[-1] = (
                table[-1][0],
                data["days"][-1]["date"].strftime("%d.%m.%Y"),
                table[-1][2],
            )

        table_str = (
            "<table border='1' style='width: 100%'><thead><tr><th>From</th>"
            + "<th>To</th><th># of running projects</th></tr></thead><tbody>"
        )
        for entry in table:
            table_str += (
                f"<tr><td>{entry[0]}</td><td>{entry[1]}</td><td>{entry[2]}</td></tr>"
            )
        table_str += "</tbody></table>"

        return [table_str]

    @classmethod
    def create_reporting_charts(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:

        if "days" not in data:
            return []

        return [
            ReportProposedProjects.create_line_diagram(
                labels=[day["date"] for day in data["days"]],
                values=[day["data"] for day in data["days"]],
                labels_axis_name="Date",
                values_axis_name=f"Running projects",
            )
        ]
