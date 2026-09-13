from datetime import datetime, timezone

from perseus.datamanager import DatabaseManager, Project

from .base import PublicProjectManager


class DatabasePublicProjectManager(PublicProjectManager):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def find_by(
        self,
        *,
        page: int,
        limit: int,
        search: str | None = None,
        project_types: list[str] | None = None,
        scientific_fields: list[str] | None = None,
    ) -> tuple[list[Project], int]:
        search_filter = self._build_search_filter(
            search, project_types, scientific_fields
        )

        projects = self.db_manager.get_items(
            Project,
            search_filter=search_filter,
            sort_by={"start": -1},
            page=page,
            size=limit,
        )
        count = self.db_manager.count_items(Project, search_filter=search_filter) or 0

        return projects or [], count

    def find(self, project_oid: str) -> Project | None:
        return self.db_manager.get_item(
            Project,
            oid=project_oid,
            search_filter=self._public_filter(),
        )

    def _build_search_filter(
        self,
        search: str | None,
        project_types: list[str] | None,
        scientific_fields: list[str] | None,
    ) -> dict:
        search_filter = self._public_filter()

        if search and len(search.strip()) > 0:
            search_filter["$and"].append({"$text": {"$search": search.strip()}})

        if project_types:
            search_filter["$and"].append({"project_type": {"$in": project_types}})

        if scientific_fields:
            search_filter["$and"].append(
                {
                    "$or": [
                        {
                            "$and": [
                                {"scientific_fields.version": version},
                                {"scientific_fields.subject_id": subject_id},
                            ]
                        }
                        for version, subject_id in (
                            value.split("/", 1) for value in scientific_fields
                        )
                    ]
                }
            )

        return search_filter

    def _public_filter(self) -> dict:
        now = datetime.now(tz=timezone.utc).isoformat()

        return {
            "$and": [
                {"start": {"$lte": now}},
                {"end": {"$gte": now}},
                {"public_information.approval": True},
            ]
        }
