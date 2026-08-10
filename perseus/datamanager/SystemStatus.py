from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from perseus.datamanager import DatabaseItem
from perseus.documentation import (
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class SystemStatusService(DatabaseItem):
    """Represents a service shown on the system status page.

    Instances describe either a cluster-specific service or a central service
    that can be referenced by status entries. Services are intended to be kept
    permanently for historical reporting, so they are deactivated via
    ``is_active`` instead of being deleted.

    Attributes:
        name: Human-readable service name displayed on the status page.
        domain: Scope of the service. ``cluster`` requires a valid
            ``cluster_id``; ``central_services`` represents non-cluster
            services.
        cluster_id: Identifier of the related cluster when ``domain`` is
            ``cluster``.
        linked_resource_id: Optional identifier of a related resource that must
            exist in the database when provided.
        display_rank: Sort position used when rendering services.
        is_active: Marks whether the service is still active.
    """

    name: str
    domain: Literal["cluster", "central_services"] = "central_services"
    cluster_id: Optional[str] = None
    linked_resource_id: Optional[str] = None
    display_rank: int = 0
    is_active: bool = True

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        return data

    @classmethod
    def load(cls, **kwargs):
        return SystemStatusService(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = SystemStatusService._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "domain",
                    EndpointDocumentationPropertyType.STRING,
                    default="central_services",
                    enum=["cluster", "central_services"],
                ),
                EndpointDocumentationProperty(
                    "cluster_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "linked_resource_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "display_rank", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "is_active", EndpointDocumentationPropertyType.BOOLEAN
                ),
            ]
        )

        return base


@dataclass(kw_only=True)
class SystemStatusCategory(str, Enum):
    """Lists the supported categories for a system status entry."""

    RUNNING = "running"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    MAINTENANCE = "maintenance"


@dataclass(kw_only=True)
class SystemStatusEntry(DatabaseItem):
    """Represents a timed status message for one or more services.

    Entries are displayed on the system status page while they are active. An
    entry is considered active when the current time falls between ``start`` and
    ``end``. ``None`` is treated as an open boundary, so entries without
    ``start`` or ``end`` can already be active or remain active indefinitely.
    Expired entries are preserved for later statistics and reporting.

    Attributes:
        service_oids: Object IDs of the referenced
            :class:`SystemStatusService` instances.
        title: Short headline displayed for the status entry.
        description: Detailed text describing the status.
        category: Severity or informational category shown in the UI.
        status_type: Free-form type description.
        start: Optional start timestamp from which the entry becomes active.
        end: Optional end timestamp until which the entry remains active.
        global_alert: Indicates whether the entry should be highlighted as a
            global alert.
    """

    service_oids: list[str]
    title: str
    description: str
    category: SystemStatusCategory
    status_type: str
    start: Optional[datetime] = None
    end: Optional[datetime] = None
    global_alert: bool = False

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        if self.start is not None:
            data["start"] = self.start.isoformat()

        if self.end is not None:
            data["end"] = self.end.isoformat()

        data["category"] = self.category.value

        return data

    @classmethod
    def load(cls, **kwargs):
        kwargs["start"] = (
            datetime.fromisoformat(kwargs["start"])
            if isinstance(kwargs.get("start"), str)
            else kwargs.get("start")
        )
        kwargs["end"] = (
            datetime.fromisoformat(kwargs["end"])
            if isinstance(kwargs.get("end"), str)
            else kwargs.get("end")
        )
        kwargs["category"] = SystemStatusCategory(kwargs["category"])

        return SystemStatusEntry(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        base = SystemStatusEntry._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
        )

        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "service_oids",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "title", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "description", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "category",
                    EndpointDocumentationPropertyType.STRING,
                    enum=["running", "info", "warning", "error"],
                ),
                EndpointDocumentationProperty(
                    "status_type", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "end", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "global_alert", EndpointDocumentationPropertyType.BOOLEAN
                ),
            ]
        )

        return base
