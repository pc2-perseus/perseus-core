from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    ComputeProject,
    DatabaseManager,
    Job,
    JobState,
    Person,
    Project,
)

from ...security import get_user_from_headers
from ..BaseService import BaseService


class ComputeProjects(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/compute-projects"

    @classmethod
    def initialize(cls):
        pass

    @classmethod
    def _visible_projects_filter(cls, user: Person) -> dict[str, Any]:
        return {
            "$or": [
                {"principal_investigator_id": str(user.db_id)},
                {"person_of_contact_id": str(user.db_id)},
                {"member_ids": {"$in": [str(user.db_id)]}},
                {
                    "compute_projects": {
                        "$elemMatch": {"member_ids": {"$in": [str(user.db_id)]}}
                    }
                },
            ]
        }

    @classmethod
    def _can_view_project_jobs(cls, project: Project, user: Person) -> bool:
        user_oid = str(user.db_id)
        return user_oid in {
            project.principal_investigator_id,
            project.person_of_contact_id,
        }

    @classmethod
    def _visible_compute_projects(
        cls, project: Project, user: Person
    ) -> list[ComputeProject]:
        user_oid = str(user.db_id)
        if cls._can_view_project_jobs(project, user) or user_oid in project.member_ids:
            return project.compute_projects

        return [
            compute_project
            for compute_project in project.compute_projects
            if user_oid in compute_project.member_ids
        ]

    @classmethod
    def _recent_job_buckets(cls, jobs: list[Job], today: date) -> list[dict[str, Any]]:
        counts = defaultdict(int)
        for job in jobs:
            if job.submitted is None:
                continue
            submitted = job.submitted
            if submitted.tzinfo is not None:
                submitted = submitted.astimezone(UTC)
            counts[submitted.date().isoformat()] += 1

        return [
            {
                "date": (today - timedelta(days=days_ago)).isoformat(),
                "count": counts[(today - timedelta(days=days_ago)).isoformat()],
            }
            for days_ago in range(13, -1, -1)
        ]

    @classmethod
    def handle_get(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if path != "":
            raise HTTPException(status_code=404, detail="Not found")

        user = get_user_from_headers(headers, throw=True)
        db_manager = DatabaseManager()

        projects = (
            db_manager.get_items(
                Project,
                search_filter=cls._visible_projects_filter(user),
            )
            or []
        )

        today = datetime.now(tz=UTC).date()
        recent_start = datetime.combine(
            today - timedelta(days=13), time.min, tzinfo=UTC
        )
        items = []
        for project in projects:
            states = project.state_machine.current_states()
            if "Archive" in states:
                continue

            for compute_project in cls._visible_compute_projects(project, user):
                base_filter = {
                    "project_oid": str(project.db_id),
                    "compute_project_id": compute_project.compute_project_id,
                }
                recent_jobs = db_manager.get_items(
                    Job,
                    search_filter={
                        **base_filter,
                        "submitted": {"$gte": recent_start.isoformat()},
                    },
                )
                if recent_jobs is None:
                    recent_jobs = []

                pending_running_filter = {
                    **base_filter,
                    "state": {"$in": [JobState.PENDING.value, JobState.RUNNING.value]},
                }
                if not cls._can_view_project_jobs(project, user):
                    pending_running_filter["user"] = user.username

                pending_running_jobs = db_manager.get_items(
                    Job,
                    search_filter=pending_running_filter,
                )
                if pending_running_jobs is None:
                    pending_running_jobs = []

                items.append(
                    {
                        "project_oid": str(project.db_id),
                        "title": project.title,
                        "compute_project_id": compute_project.compute_project_id,
                        "start": project.start,
                        "end": project.end,
                        "states": states,
                        "recent_jobs": cls._recent_job_buckets(recent_jobs, today),
                        "pending_running_jobs": len(pending_running_jobs),
                        "granted_resources": [
                            granted_resource.db_repr()
                            for granted_resource in project.granted_resources
                            if granted_resource.compute_project_id
                            == compute_project.compute_project_id
                        ],
                    }
                )

        return {"items": items}
