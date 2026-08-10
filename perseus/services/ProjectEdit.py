# pylint: disable=R0401
from typing import Any, Annotated
import inspect
from datetime import datetime
from fastapi import Cookie, HTTPException, status

from perseus.security import CoreRoleName, get_token_username
from perseus.datamanager import (
    DatabaseManager,
    dfg_classifications,
    Funding,
    ResourceValue,
    ScientificField,
    Person,
    Organization,
    Project,
    PublicInformation,
    Institute,
    Source,
    LimitValue,
)
from perseus.state_machine import Event
import perseus.states
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)

from .BaseService import BaseService
from ..datamanager.kwargs_by_dataclass import kwargs_by_dataclass


class ProjectEdit(BaseService):
    @classmethod
    def initialize(cls):
        ProjectEdit.add_permission(CoreRoleName.OWNER)

        get_doc = EndpointDocumentation(
            "options", "Get options for the project edit frontend"
        )
        get_doc.add_response(
            200,
            "Project edit options were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "source_names",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "project_types",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "calls",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "states",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "scientific_fields",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "version", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "subject_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "persons",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Person.openapi_documentation_property(property_name="items"),
                ),
                EndpointDocumentationProperty(
                    "institutes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Institute.openapi_documentation_property(
                        property_name="items"
                    ),
                ),
                EndpointDocumentationProperty(
                    "organizations",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Organization.openapi_documentation_property(
                        property_name="items"
                    ),
                ),
            ],
            {
                "source_names": ["PDF-PROPOSAL", "INTERNAL"],
                "project_types": ["normal", "small", "large"],
                "scientific_fields": [
                    {
                        "version": "2016",
                        "subject_id": "101",
                        "name": "Ancient Cultures",
                    },
                    {"version": "2016", "subject_id": "102", "name": "History"},
                ],
                "calls": ["2023-01", "2021-04"],
                "persons": [
                    {
                        "_id": "68b15a9a40270bcb2d90e0ca",
                        "files": {},
                        "file_tags": {},
                        "username": "Victoria.Johnson",
                        "title": "Dr.",
                        "firstname": "Victoria",
                        "lastname": "Johnson",
                        "email": "Victoria.Johnson@mail-provider.com",
                        "phone": "null",
                        "homepage": "https://example-university.com/person/Victoria-Johnson",
                        "nationalities": ["SE"],
                        "location": "null",
                    },
                    {
                        "_id": "68b15a9a40270bcb2d90e0cc",
                        "files": {},
                        "file_tags": {},
                        "username": "Elijah.Anderson",
                        "title": "null",
                        "firstname": "Elijah",
                        "lastname": "Anderson",
                        "email": "Elijah.Anderson@mail-provider.com",
                        "phone": "null",
                        "homepage": "https://example-university.com/person/Elijah-Anderson",
                        "nationalities": ["DK"],
                        "location": "null",
                    },
                ],
                "institutes": [
                    {
                        "_id": "68b15a9b40270bcb2d90e0d2",
                        "files": {},
                        "file_tags": {},
                        "name": "Biochemistry Center (BZH)",
                        "secondary_names": [],
                        "organization_id": "68b15a9b40270bcb2d90e0d1",
                    },
                    {
                        "_id": "68b15a9b40270bcb2d90e0d3",
                        "files": {},
                        "file_tags": {},
                        "name": "Astronomisches Rechen-Institut",
                        "secondary_names": [],
                        "organization_id": "68b15a9b40270bcb2d90e0d1",
                    },
                ],
                "organizations": [
                    {
                        "_id": "68b15a9b40270bcb2d90e0d1",
                        "files": {},
                        "file_tags": {},
                        "name": "Universität Heidelberg",
                        "secondary_names": [],
                        "location": {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "country": "DE",
                            "state": "BW",
                            "postal_code": "69120",
                            "city": "Heidelberg",
                            "street": "Im Neuenheimer Feld 328",
                        },
                    },
                    {
                        "_id": "68b15a9b40270bcb2d90e0e6",
                        "files": {},
                        "file_tags": {},
                        "name": "Deutsches Krebsforschungszentrum",
                        "secondary_names": [],
                        "location": {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "country": "DE",
                            "state": "BW",
                            "postal_code": "69120",
                            "city": "Heidelberg",
                            "street": "Im Neuenheimer Feld 280",
                        },
                    },
                ],
                "states": ["Archive", "ComputeProjectRunning", "InitialState"],
            },
        )

        post_doc = EndpointDocumentation(
            "{project_oid}",
            "Edit a project",
            request_body=EndpointDocumentationProperty(
                "payload",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "comment",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    Project.openapi_documentation_property(
                        accept_null=True, property_name="edited_project"
                    ),
                ],
            ),
        )

        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                description="The oid of the project to edit",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )

        post_doc.add_response(
            200,
            "Project was updated successfully",
            [
                EndpointDocumentationProperty(
                    "response", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"response": True},
        )

        ProjectEdit.add_get_documentation(get_doc)
        ProjectEdit.add_post_documentation(post_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "options":
            db_manager = DatabaseManager()

            all_scientific_fields = []
            for k, v in dfg_classifications.items():
                for k2, v2 in v.items():
                    all_scientific_fields.append(
                        {"version": k, "subject_id": k2, "name": v2["name"]}
                    )

            all_persons = db_manager.get_items(Person)
            all_institutes = db_manager.get_items(Institute)
            all_organizations = db_manager.get_items(Organization)

            return {
                "source_names": db_manager.get_distinct_values(
                    Project, "source.name", str, allow_none=False
                ),
                "project_types": db_manager.get_distinct_values(
                    Project, "project_type", str, allow_none=False
                ),
                "scientific_fields": all_scientific_fields,
                "calls": db_manager.get_distinct_values(
                    Project, "call", str, allow_none=False
                ),
                "persons": (
                    [p.json_repr() for p in all_persons]
                    if all_persons is not None
                    else []
                ),
                "institutes": (
                    [ins.json_repr() for ins in all_institutes]
                    if all_institutes is not None
                    else []
                ),
                "organizations": (
                    [org.json_repr() for org in all_organizations]
                    if all_organizations is not None
                    else []
                ),
                "states": [
                    item[1].__name__
                    for item in inspect.getmembers(perseus.states, inspect.isclass)
                    if (
                        issubclass(item[1], perseus.states.BaseState)
                        and not item[0] == perseus.states.BaseState.__name__
                        and not item[0] == perseus.states.PushState.__name__
                    )
                ],
            }

        return {
            "source_names": [],
            "project_types": [],
            "scientific_fields": [],
            "calls": [],
            "persons": [],
            "institutes": [],
            "organizations": [],
            "states": [],
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        comment: str | None = None,
        edited_project: dict[str, Any] | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0913,R0914,R0915,R0917
        if fastapi_session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not resolve caller identity",
            )
        token_username = get_token_username(fastapi_session)
        if token_username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not resolve caller identity",
            )
        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=path)
        if project is None:
            return {"response": False}

        if (
            "source" in edited_project
            and edited_project["source"] is not None
            and "name" in edited_project["source"]
        ):
            if project.source is None:
                project.source = Source(
                    name="",
                    foreign_id="",
                    created=datetime.now(),
                    raw={},
                )
            project.source.name = edited_project["source"]["name"]

        if (
            "source" in edited_project
            and edited_project["source"] is not None
            and "foreign_id" in edited_project["source"]
        ):
            if project.source is None:
                project.source = Source(
                    name="PERSEUS",
                    foreign_id="",
                    created=datetime.now(),
                    raw={},
                )
            project.source.foreign_id = edited_project["source"]["foreign_id"]

        if (
            "source" in edited_project
            and edited_project["source"] is not None
            and "predecessor_id" in edited_project["source"]
        ):
            if project.source is None:
                project.source = Source(
                    name="PERSEUS",
                    foreign_id="",
                    created=datetime.now(),
                    raw={},
                )
            project.source.predecessor_id = (
                None
                if edited_project["source"]["predecessor_id"] == ""
                else edited_project["source"]["predecessor_id"]
            )

        if project.source is not None:
            project.source.is_followup = project.source.predecessor_id is not None

        if "abbreviation" in edited_project:
            project.abbreviation = edited_project["abbreviation"]

        if "project_type" in edited_project:
            project.project_type = edited_project["project_type"]

        if "title" in edited_project:
            project.title = edited_project["title"]

        if "description" in edited_project:
            project.description = edited_project["description"]

        if "start" in edited_project:
            project.start = datetime.fromisoformat(edited_project["start"])

        if "end" in edited_project:
            project.end = datetime.fromisoformat(edited_project["end"])

        if "call" in edited_project:
            project.call = edited_project["call"]

        if "is_active" in edited_project:
            project.is_active = edited_project["is_active"]

        if "principal_investigator_id" in edited_project:
            project.principal_investigator_id = edited_project[
                "principal_investigator_id"
            ]

        if "person_of_contact_id" in edited_project:
            project.person_of_contact_id = edited_project["person_of_contact_id"]

        if "affiliation_id" in edited_project:
            project.affiliation_id = edited_project["affiliation_id"]

        if "scientific_fields" in edited_project:
            project.scientific_fields = [
                ScientificField.load(**kwargs_by_dataclass(ScientificField, **item))
                for item in edited_project["scientific_fields"]
            ]

        if "requested_resources" in edited_project:
            project.requested_resources = [
                ResourceValue.load(**kwargs_by_dataclass(ResourceValue, **item))
                for item in edited_project["requested_resources"]
            ]

        if "granted_resources" in edited_project:
            project.granted_resources = [
                ResourceValue.load(**kwargs_by_dataclass(ResourceValue, **item))
                for item in edited_project["granted_resources"]
            ]

        if "requested_limits" in edited_project:
            project.requested_limits = [
                LimitValue.load(**kwargs_by_dataclass(LimitValue, **item))
                for item in edited_project["requested_limits"]
            ]

        if "granted_limits" in edited_project:
            project.granted_limits = [
                LimitValue.load(**kwargs_by_dataclass(LimitValue, **item))
                for item in edited_project["granted_limits"]
            ]

        if "funding" in edited_project:
            project.funding = [
                Funding.load(**kwargs_by_dataclass(Funding, **item))
                for item in edited_project["funding"]
            ]

        if (
            "public_information" in edited_project
            and edited_project["public_information"] is not None
        ):
            project.public_information = PublicInformation.load(
                **kwargs_by_dataclass(
                    PublicInformation, **edited_project["public_information"]
                )
            )

        state_overwrite = None
        if (
            "state_machine" in edited_project
            and "current_states" in edited_project["state_machine"]
            and set(project.state_machine.current_states())
            != set(edited_project["state_machine"]["current_states"])
        ):
            state_overwrite = edited_project["state_machine"]["current_states"]

        project.state_machine.add_event(
            Event(
                state_id="MANUAL_CHANGE",
                value=list(kwargs.keys()),
                comment=comment,
                by=token_username,
                state_overwrite=state_overwrite,
            )
        )

        oid = db_manager.add_item(project)
        if oid is None:
            return {"response": False}
        return {"response": True}
