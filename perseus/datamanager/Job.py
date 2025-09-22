from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Job(DatabaseItem):
    job_id: int
    project_oid: str
    compute_project_id: str
    cluster_id: str
    start: datetime
    user: str | None = None
    state: str | None = None
    cluster_cockpit_id: int | None = None
    additional_data: dict[str, Any] = field(default_factory=dict)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["start"] = self.start.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "Job":
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        return Job(**kwargs)
