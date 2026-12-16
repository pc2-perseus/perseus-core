from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, ClassVar

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem


class JobState(Enum):
    BOOT_FAIL = "BOOT_FAIL"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    DEADLINE = "DEADLINE"
    FAILED = "FAILED"
    NODE_FAIL = "NODE_FAIL"
    OUT_OF_MEMORY = "OUT_OF_MEMORY"
    PENDING = "PENDING"
    PREEMPTED = "PREEMPTED"
    REQUEUED = "REQUEUED"
    RESIZING = "RESIZING"
    REVOKED = "REVOKED"
    RUNNING = "RUNNING"
    SUSPENDED = "SUSPENDED"
    TIMEOUT = "TIMEOUT"


@dataclass(kw_only=True)
class Job(DatabaseItem):
    # Compound indexes for the job lists and the uniqueness of jobs. A job without a
    # group is identified by cluster and job id; an array task by cluster, group and
    # index, because a pending task is reported with the job id of the array and
    # receives its own job id when it starts.
    COMPOUND_INDEXES: ClassVar[list[dict[str, Any]]] = [
        {
            "keys": [("cluster_id", 1), ("job_id", 1)],
            "unique": True,
            "partialFilterExpression": {"group_id": {"$type": "null"}},
        },
        {
            "keys": [("cluster_id", 1), ("group_id", 1), ("group_index", 1)],
            "unique": True,
            "partialFilterExpression": {"group_id": {"$type": "number"}},
        },
        {
            "keys": [
                ("project_oid", 1),
                ("compute_project_id", 1),
                ("list_entry", 1),
                ("submitted", -1),
                ("job_id", 1),
            ]
        },
        {
            "keys": [
                ("project_oid", 1),
                ("compute_project_id", 1),
                ("user", 1),
                ("list_entry", 1),
                ("submitted", -1),
                ("job_id", 1),
            ]
        },
        {
            "keys": [
                ("project_oid", 1),
                ("compute_project_id", 1),
                ("group_id", 1),
                ("group_index", 1),
            ]
        },
        {"keys": [("user", 1), ("submitted", -1), ("job_id", 1)]},
    ]

    job_id: int = field(metadata={"db": {"index": True}})
    group_id: int | None = field(default=None, metadata={"db": {"index": True}})
    group_index: int | None = field(default=None, metadata={"db": {"index": True}})
    job_name: str | None = None
    project_oid: str = field(metadata={"db": {"index": True}})
    compute_project_id: str = field(metadata={"db": {"index": True}})
    cluster_id: str = field(metadata={"db": {"index": True}})
    partition: str | None = None
    nodes: list[str] = field(default_factory=list)
    allocated_resources: list[str] = field(default_factory=list)
    working_directory: str | None = None
    submitted: datetime | None = None
    start: datetime | None = None
    end: datetime | None = None
    time_limit: int | None = None
    user: str | None = None
    state: JobState | None = None
    priority_id: str | None = None
    reservation: str | None = None
    reason: str | None = None
    cluster_cockpit_id: int | None = None
    additional_data: dict[str, Any] = field(default_factory=dict)
    # Whether the job is shown in the job list of its compute project: jobs without
    # a group and the task with the lowest index of each group. JobManager maintains
    # it; if it is not set, a job without a group or with index 0 is listed.
    list_entry: bool | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        for key in ("submitted", "start", "end"):
            if data[key] is not None:
                data[key] = data[key].isoformat()
        if data["state"] is not None:
            data["state"] = data["state"].value
        if data["list_entry"] is None:
            data["list_entry"] = self.group_id is None or self.group_index == 0
        return data

    @classmethod
    def load(cls, **kwargs) -> "Job":
        for key in ("submitted", "start", "end"):
            if kwargs.get(key) is not None and not isinstance(kwargs[key], datetime):
                kwargs[key] = datetime.fromisoformat(kwargs[key])
        if kwargs.get("state") is not None and not isinstance(
            kwargs["state"], JobState
        ):
            kwargs["state"] = JobState(kwargs["state"])
        return Job(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Job._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        nullable_string = (
            EndpointDocumentationPropertyType.STRING,
            EndpointDocumentationPropertyType.NULL,
        )
        nullable_number = (
            EndpointDocumentationPropertyType.NUMBER,
            EndpointDocumentationPropertyType.NULL,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "job_id", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty("group_id", *nullable_number),
                EndpointDocumentationProperty("group_index", *nullable_number),
                EndpointDocumentationProperty("job_name", *nullable_string),
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "cluster_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty("partition", *nullable_string),
                EndpointDocumentationProperty(
                    "nodes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "allocated_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty("working_directory", *nullable_string),
                EndpointDocumentationProperty("submitted", *nullable_string),
                EndpointDocumentationProperty("start", *nullable_string),
                EndpointDocumentationProperty("end", *nullable_string),
                EndpointDocumentationProperty("time_limit", *nullable_number),
                EndpointDocumentationProperty("user", *nullable_string),
                EndpointDocumentationProperty(
                    "state",
                    *nullable_string,
                    enum=[state.value for state in JobState],
                ),
                EndpointDocumentationProperty("priority_id", *nullable_string),
                EndpointDocumentationProperty("reservation", *nullable_string),
                EndpointDocumentationProperty("reason", *nullable_string),
                EndpointDocumentationProperty("cluster_cockpit_id", *nullable_number),
                EndpointDocumentationProperty(
                    "list_entry", EndpointDocumentationPropertyType.BOOLEAN
                ),
                EndpointDocumentationProperty(
                    "additional_data", EndpointDocumentationPropertyType.OBJECT
                ),
            ]
        )
        return base
