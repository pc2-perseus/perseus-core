from abc import ABC, abstractmethod
from datetime import datetime

from perseus.datamanager import (
    SystemStatusCategory,
    SystemStatusEntry,
    SystemStatusService,
)
from perseus.services.system_status import UNSET


class SystemStatusEntryManager(ABC):
    @abstractmethod
    def find_by(
        self,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[SystemStatusEntry]:
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def delete(self, entry: SystemStatusEntry) -> None:
        pass
