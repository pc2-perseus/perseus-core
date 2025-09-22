from typing import Any
from datetime import datetime, timezone
from itertools import groupby

from perseus.security import CoreRoleName
from perseus.datamanager import DatabaseManager, Project, Source
from perseus.logger import production_logger
from perseus.states.default_state_machine import default_state_machine

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class ProjectCreate(BaseService):
    @classmethod
    def initialize(cls):
        ProjectCreate.add_permission(CoreRoleName.OWNER)
        ProjectCreate.add_frontend_menu_item("Create Project", "NoteAdd")

        get_doc = EndpointDocumentation("options", "Get types and calls options")
        get_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "types",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ),
                EndpointDocumentationProperty(
                    "calls",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ),
            ],
            {
                "types": ["large", "normal", "small", "starter", "test"],
                "calls": [
                    "2018-02",
                    "2019-01",
                    "2019-02",
                    "2020-01",
                    "2020-02",
                    "2021-01",
                    "2021-02",
                    "2022-01",
                    "2022-02",
                    "2022-03",
                    "2022-04",
                    "2023-01",
                    "2023-02",
                    "2023-03",
                    "2023-04",
                    "2024-01",
                    "2024-02",
                    "2024-03",
                    "2024-04",
                    "2025-01",
                ],
            },
        )

        post_doc = EndpointDocumentation("create", "Create Project")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "abbreviation",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "project_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "call",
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
            ],
        )
        post_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "oid", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"oid": "6727c30638a62c9a1db7e40c"},
        )

        ProjectCreate.add_get_documentation(
            get_doc,
            "Fetch possible values for fields 'project_type' and 'call'.",
        )
        ProjectCreate.add_post_documentation(
            post_doc,
            "Create a new project with basic project data. You can add more details later via the ProjectEdit endpoint.",
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "options":
            db_manager = DatabaseManager()
            all_calls = db_manager.get_distinct_values(
                Project, "call", str, allow_none=False
            )

            all_types = db_manager.get_distinct_values(
                Project, "project_type", str, allow_none=False
            )
            return {"types": all_types, "calls": all_calls}
        return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        abbreviation: str | None = None,
        title: str | None = None,
        project_type: str | None = None,
        call: str | None = None,
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0913,R0917
        if path == "create":
            db_manager = DatabaseManager()
            perseus_projects = db_manager.get_items(Project, {"source.name": "PERSEUS"})
            if perseus_projects is None:
                return {"oid": None}
            source = Source(
                name="PERSEUS",
                foreign_id=str(len(perseus_projects) + 1),
                is_followup=False,
                created=datetime.now(tz=timezone.utc),
                raw={},
                predecessor_id=None,
            )

            new_project = Project(
                abbreviation=abbreviation,
                title=title,
                description=None,
                project_type=project_type,
                call=call,
                source=source,
                scientific_fields=[],
                start=datetime.fromisoformat(start),
                end=datetime.fromisoformat(end),
                state_machine=default_state_machine(),
                principal_investigator_id=None,
                person_of_contact_id=None,
                affiliation_id=None,
                requested_resources=[],
                requested_limits=[],
                custom_fields={},
                data_deletion_periods=[],
            )
            oid = db_manager.add_item(new_project)
            if oid is None:
                production_logger.error(
                    "Could not add project (%s, #%s)",
                    new_project.source.name,
                    new_project.source.foreign_id,
                )
            else:
                production_logger.info(
                    "Added new project (%s, #%s) " + "with internal id %s",
                    new_project.source.name,
                    new_project.source.foreign_id,
                    str(oid),
                )
                return {"oid": str(oid)}
            return {"oid": None}
        return {}
