from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    SystemStatusEntry,
    SystemStatusCategory,
    SystemStatusService,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.services import BaseService

# helper to distinguish unset values from None
_UNSET = object()


def _active_entries_search_filter(now: datetime | None = None) -> dict:
    """Builds the query for entries not yet ended at the given timestamp."""
    if now is None:
        now = datetime.now(tz=timezone.utc)

    current_datetime = now.isoformat()
    return {"$or": [{"end": None}, {"end": {"$gte": current_datetime}}]}


class SystemStatusEntries(BaseService):
    @classmethod
    def initialize(cls):
        return

    @classmethod
    def get_get_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "entries", "Fetch current and upcoming system status entries"
        )
        documentation.add_response(
            200,
            "Entries were fetched successfully",
            [
                EndpointDocumentationProperty(
                    "entries",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=SystemStatusEntry.openapi_documentation_property(),
                )
            ],
            {
                "entries": [
                    {
                        "_id": "6734a385088ed7cad3c387bd",
                        "files": {},
                        "file_tags": {},
                        "service_oids": ["6734a385088ed7cad3c387ba"],
                        "title": "Login node maintenance",
                        "description": "Login nodes are unavailable during maintenance.",
                        "category": "warning",
                        "status_type": "maintenance",
                        "start": "2026-06-10T10:00:00+00:00",
                        "end": "2026-06-10T12:00:00+00:00",
                        "global_alert": True,
                    }
                ]
            },
        )
        return documentation

    @classmethod
    def get_post_new_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "entries/new", "Create a system status entry"
        )
        documentation.request_body = cls._entry_request_body()
        documentation.add_response(
            200,
            "Entry was created successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(400, "Required fields are missing or invalid")
        documentation.add_response(404, "Referenced service was not found")
        return documentation

    @classmethod
    def get_post_update_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "entries/{entry_oid}", "Update a system status entry"
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                "entry_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the system status entry to update",
                required=True,
            )
        )
        documentation.request_body = cls._entry_request_body()
        documentation.add_response(
            200,
            "Entry was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(400, "Required fields are missing or invalid")
        documentation.add_response(404, "Entry or referenced service was not found")
        return documentation

    @classmethod
    def get_delete_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "entries/{entry_oid}", "Delete a system status entry"
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                "entry_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the system status entry to delete",
                required=True,
            )
        )
        documentation.add_response(
            200,
            "Entry was deleted successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(400, "Required fields are missing")
        documentation.add_response(404, "Entry was not found")
        return documentation

    @classmethod
    def _entry_request_body(cls) -> EndpointDocumentationProperty:
        return EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "service_oids",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "description",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "category",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                    enum=["running", "info", "warning", "error"],
                ),
                EndpointDocumentationProperty(
                    "status_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "start",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "end",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "global_alert",
                    EndpointDocumentationPropertyType.BOOLEAN,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )

    @classmethod
    def _save_result(cls, result) -> dict[str, bool]:
        return {"result": result is not None}

    @classmethod
    def _get_entry_or_404(
        cls, db_manager: DatabaseManager, entry_oid: str
    ) -> SystemStatusEntry:
        entry = db_manager.get_item(SystemStatusEntry, oid=entry_oid)
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        return entry

    @classmethod
    def _ensure_services_exist(
        cls, db_manager: DatabaseManager, service_oids: list[str]
    ) -> None:
        for service_oid in service_oids:
            service = db_manager.get_item(SystemStatusService, oid=service_oid)
            if service is None:
                raise HTTPException(
                    status_code=404, detail=f"Service {service_oid} not found"
                )

    @classmethod
    def _parse_category(cls, category: SystemStatusCategory | str):
        if isinstance(category, SystemStatusCategory):
            return category

        try:
            return SystemStatusCategory(category)
        except ValueError as exception:
            raise HTTPException(
                status_code=400, detail="Invalid category"
            ) from exception

    @classmethod
    def _parse_datetime(cls, value: datetime | str | None) -> datetime | None:
        if value is None:
            return value

        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)

        try:
            parsed_value = datetime.fromisoformat(value)
        except ValueError as exception:
            raise HTTPException(
                status_code=400, detail="Invalid datetime"
            ) from exception

        if parsed_value.tzinfo is None:
            return parsed_value.replace(tzinfo=timezone.utc)

        return parsed_value.astimezone(timezone.utc)

    @classmethod
    def _apply_entry_updates(
        cls,
        entry: SystemStatusEntry,
        service_oids: list[str] | None,
        title: str | None,
        description: str | None,
        category: SystemStatusCategory | str | None,
        status_type: str | None,
        start: datetime | str | None | object,
        end: datetime | str | None | object,
        global_alert: bool | None,
    ) -> None:
        if service_oids is not None:
            entry.service_oids = service_oids

        if title is not None:
            entry.title = title

        if description is not None:
            entry.description = description

        if category is not None:
            entry.category = cls._parse_category(category)

        if status_type is not None:
            entry.status_type = status_type

        if start is not _UNSET:
            entry.start = cls._parse_datetime(start)

        if end is not _UNSET:
            entry.end = cls._parse_datetime(end)

        if global_alert is not None:
            entry.global_alert = global_alert

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()

        entries = db_manager.get_items(
            SystemStatusEntry, search_filter=_active_entries_search_filter()
        )

        if entries is None:
            entries = []

        return {"entries": [entry.json_repr() for entry in entries]}

    @classmethod
    def handle_post(
        cls,
        path: str,
        service_oids: list[str] | None = None,
        title: str | None = None,
        description: str | None = None,
        category: SystemStatusCategory | None = None,
        status_type: str | None = None,
        start: datetime | str | None | object = _UNSET,
        end: datetime | str | None | object = _UNSET,
        global_alert: bool | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "new":
            if (
                service_oids is None
                or title is None
                or description is None
                or status_type is None
                or category is None
            ):
                raise HTTPException(status_code=400, detail="Missing required fields")

            db_manager = DatabaseManager()
            parsed_category = cls._parse_category(category)
            parsed_start = None if start is _UNSET else cls._parse_datetime(start)
            parsed_end = None if end is _UNSET else cls._parse_datetime(end)

            cls._ensure_services_exist(db_manager, service_oids)

            entry = SystemStatusEntry(
                service_oids=service_oids,
                title=title,
                description=description,
                category=parsed_category,
                status_type=status_type,
                start=parsed_start,
                end=parsed_end,
            )

            if global_alert is not None:
                entry.global_alert = global_alert

            return cls._save_result(db_manager.add_item(entry))

        elif path is not None:
            db_manager = DatabaseManager()
            entry = cls._get_entry_or_404(db_manager, path)

            if service_oids is not None:
                cls._ensure_services_exist(db_manager, service_oids)

            cls._apply_entry_updates(
                entry,
                service_oids,
                title,
                description,
                category,
                status_type,
                start,
                end,
                global_alert,
            )

            return cls._save_result(db_manager.add_item(entry))

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        if path is None:
            raise HTTPException(status_code=400, detail="Missing required fields")

        entry_oid = path
        db_manager = DatabaseManager()
        entry = cls._get_entry_or_404(db_manager, entry_oid)

        result = db_manager.delete_item(item=entry)

        if result is None:
            return {"result": False}
        return {"result": result}
