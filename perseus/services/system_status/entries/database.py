from datetime import datetime, timezone

from perseus.datamanager import (
    DatabaseManager,
    SystemStatusCategory,
    SystemStatusEntry,
    SystemStatusService,
)
from perseus.services.system_status import UNSET

from . import SystemStatusEntryManager


class DatabaseSystemStatusEntryManager(SystemStatusEntryManager):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def find_by(
        self,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[SystemStatusEntry]:
        start = self._normalize_datetime(start)
        end = self._normalize_datetime(end)

        search_filter = {}
        overlap_filters = []

        if start is not None:
            overlap_filters.append(
                {
                    "$or": [
                        {"end": None},
                        {"end": {"$gte": start.isoformat()}},
                    ]
                }
            )

        if end is not None:
            overlap_filters.append(
                {
                    "$or": [
                        {"start": None},
                        {"start": {"$lte": end.isoformat()}},
                    ]
                }
            )

        if len(overlap_filters) > 0:
            search_filter["$and"] = overlap_filters

        return self.db_manager.get_items(SystemStatusEntry, search_filter=search_filter)

    def add(
        self,
        services: list[SystemStatusService],
        title: str,
        description: str,
        category: SystemStatusCategory,
        status_type: str,
        start: datetime | None = None,
        end: datetime | None = None,
        global_alert: bool | None = None,
    ) -> None:
        entry = SystemStatusEntry(
            service_oids=[str(service.db_id) for service in services],
            title=title,
            description=description,
            category=category,
            status_type=status_type,
            start=self._normalize_datetime(start),
            end=self._normalize_datetime(end),
        )

        if global_alert is not None:
            entry.global_alert = global_alert

        self._save_entry(entry)

    def update(
        self,
        entry: SystemStatusEntry,
        services: list[SystemStatusService] | object = UNSET,
        title: str | None = None,
        description: str | None = None,
        category: SystemStatusCategory | None = None,
        status_type: str | None = None,
        start: datetime | None | object = UNSET,
        end: datetime | None | object = UNSET,
        global_alert: bool | None = None,
    ) -> None:
        if services is not UNSET:
            entry.service_oids = [str(service.db_id) for service in services]

        if title is not None:
            entry.title = title

        if description is not None:
            entry.description = description

        if category is not None:
            entry.category = category

        if status_type is not None:
            entry.status_type = status_type

        if start is not UNSET:
            entry.start = self._normalize_datetime(start)

        if end is not UNSET:
            entry.end = self._normalize_datetime(end)

        if global_alert is not None:
            entry.global_alert = global_alert

        self._save_entry(entry)

    def delete(self, entry: SystemStatusEntry) -> None:
        if self.db_manager.delete_item(item=entry) is None:
            raise RuntimeError("Could not delete entry")

    def _save_entry(self, entry: SystemStatusEntry) -> None:
        if self.db_manager.add_item(entry) is None:
            raise RuntimeError("Could not update entry")

    @staticmethod
    def _normalize_datetime(value: datetime | None) -> datetime | None:
        if value is None:
            return value

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)
