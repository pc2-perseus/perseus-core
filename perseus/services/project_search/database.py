import re
from datetime import datetime, timezone

from bson import ObjectId

from perseus.datamanager import (
    DatabaseManager,
    Institute,
    Project,
    SearchFilter,
)
from perseus.services.PersonSearch import PersonSearch

from .base import ProjectSearchManager


class DatabaseProjectSearchManager(ProjectSearchManager):
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def get_filters(self) -> list[SearchFilter]:
        return self.db_manager.get_items(SearchFilter) or []

    def get_project(
        self, project_oid: str, action: str | None = None
    ) -> Project | None:
        project = self.db_manager.get_item(Project, oid=project_oid)
        if project is None:
            return None

        if action == "followup":
            return self.db_manager.get_item(
                Project, search_filter={"source.predecessor_id": str(project.db_id)}
            )
        if action == "predecessor":
            if project.source is None or project.source.predecessor_id is None:
                return None
            return self.db_manager.get_item(Project, oid=project.source.predecessor_id)

        return project

    def search(
        self,
        search: str | None,
        filters: dict[str, list[str | int | float | bool]],
        page: int | None = None,
        size: int | None = None,
    ) -> list[Project]:
        """Search projects, retaining state filtering and sorting after pagination."""
        search = search or ""
        pattern = re.compile(search, re.I)
        db_manager = self.db_manager
        db_filters = [
            {"abbreviation": {"$regex": pattern}},
            {"title": {"$regex": pattern}},
            {"description": {"$regex": pattern}},
            {"source.foreign_id": {"$regex": pattern}},
        ]

        if ObjectId.is_valid(search):
            db_filters.append({"_id": ObjectId(search)})

        search_person_results = PersonSearch.handle_get("search", search=search)
        if "persons" in search_person_results:
            db_filters.extend(
                [
                    {
                        "principal_investigator_id": {
                            "$in": [
                                person["_id"]
                                for person in search_person_results["persons"]
                            ]
                        },
                    },
                    {
                        "person_of_contact_id": {
                            "$in": [
                                person["_id"]
                                for person in search_person_results["persons"]
                            ]
                        },
                    },
                    {
                        "member_ids": {
                            "$in": [
                                person["_id"]
                                for person in search_person_results["persons"]
                            ]
                        },
                    },
                    {
                        "compute_projects": {
                            "$elemMatch": {
                                "member_ids": {
                                    "$in": [
                                        person["_id"]
                                        for person in search_person_results["persons"]
                                    ]
                                }
                            }
                        }
                    },
                ]
            )

        custom_filters = []
        filter_current_states = None
        for filter_id, filter_value in filters.items():
            match filter_id:
                case "project_type" | "call" | "is_active":
                    custom_filters.append({filter_id: {"$in": filter_value}})
                case "source":
                    custom_filters.append({"source.name": {"$in": filter_value}})
                case "followup":
                    custom_filters.append({"source.is_followup": {"$in": filter_value}})
                case "requested_resources" | "granted_resources":
                    custom_filters.append(
                        {f"{filter_id}.resource_id": {"$in": filter_value}}
                    )
                case "organization":
                    all_institutes = db_manager.get_items(
                        Institute,
                        search_filter={"organization_id": {"$in": filter_value}},
                    )
                    if all_institutes is not None:
                        custom_filters.append(
                            {
                                "affiliation_id": {
                                    "$in": [str(ins.db_id) for ins in all_institutes]
                                }
                            }
                        )
                case "scientific_field":
                    filter_dict = {"$or": []}
                    for value in filter_value:
                        version, subject_id = value.split("/", 2)
                        filter_dict["$or"].append(
                            {
                                "$and": [
                                    {"scientific_fields.version": version},
                                    {
                                        "scientific_fields.subject_id": subject_id,
                                    },
                                ]
                            }
                        )
                    custom_filters.append(filter_dict)
                case "state":
                    filter_current_states = filter_value
                case "person_oid":
                    custom_filters.append(
                        {
                            "$or": [
                                {
                                    "principal_investigator_id": {"$in": filter_value},
                                },
                                {
                                    "person_of_contact_id": {"$in": filter_value},
                                },
                                {
                                    "member_ids": {"$in": filter_value},
                                },
                                {
                                    "compute_projects": {
                                        "$elemMatch": {
                                            "member_ids": {"$in": filter_value}
                                        }
                                    }
                                },
                            ]
                        }
                    )

        projects = db_manager.get_items(
            Project,
            {"$and": [{"$or": db_filters}, *custom_filters]},
            page=page,
            size=size,
        )
        if projects is None:
            return []

        if filter_current_states is not None:
            projects = list(
                filter(
                    lambda p: any(
                        s
                        for s in p.state_machine.current_states()
                        if s in filter_current_states
                    ),
                    projects,
                )
            )

        projects.sort(
            key=lambda p: (
                p.start if p.start is not None else datetime.now(tz=timezone.utc)
            ),
            reverse=True,
        )

        return projects
