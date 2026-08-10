from fastapi import HTTPException
from typing import Any

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    Country,
    Location,
    Person,
    Project,
    ComputeProject,
    SSHKey,
    Identity,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)

from .BaseService import BaseService


class PersonEdit(BaseService):
    @classmethod
    def initialize(cls):
        PersonEdit.add_permission(CoreRoleName.OWNER)

        get_check_doc = EndpointDocumentation(
            "check", "Check person edit service availability"
        )
        get_check_doc.add_response(
            200,
            "Person edit service check completed successfully",
            [],
            {},
        )
        PersonEdit.add_get_documentation(get_check_doc)

        get_doc = EndpointDocumentation("{person_id}", "Get editable person fields")
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "person_id",
                description="The id of the person",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        get_doc.add_response(
            200,
            "Editable person fields were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "editable",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value", EndpointDocumentationPropertyType.STRING
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "selectable",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value",
                                EndpointDocumentationPropertyType.OBJECT,
                                properties=[
                                    EndpointDocumentationProperty(
                                        "label",
                                        EndpointDocumentationPropertyType.STRING,
                                    ),
                                    EndpointDocumentationProperty(
                                        "value",
                                        EndpointDocumentationPropertyType.STRING,
                                    ),
                                ],
                            ),
                            EndpointDocumentationProperty(
                                "options",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "label",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "value",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "addable",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "values",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "label",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "value",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ],
                                ),
                            ),
                            EndpointDocumentationProperty(
                                "options",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "label",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "value",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            {
                "editable": [
                    {"id": "firstname", "name": "Firstname", "value": "Max"},
                    {"id": "lastname", "name": "Lastname", "value": "Mustermann"},
                    {"id": "email", "name": "Email", "value": "max@example.com"},
                ],
                "selectable": [
                    {
                        "id": "cor",
                        "name": "Country of residence",
                        "value": {"label": "Germany", "value": "DE"},
                        "options": [{"label": "Germany", "value": "DE"}],
                    }
                ],
                "addable": [
                    {
                        "id": "nationalities",
                        "name": "Nationalities",
                        "values": [{"label": "Germany", "value": "DE"}],
                        "options": [{"label": "Germany", "value": "DE"}],
                    }
                ],
            },
        )
        PersonEdit.add_get_documentation(get_doc)

        post_doc = EndpointDocumentation(
            "{person_id}",
            "Edit a person",
            Person.openapi_documentation_property(property_name="data"),
        )
        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "person_id",
                description="The id of the person",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        post_doc.add_response(
            200,
            "Person was updated successfully",
            [
                EndpointDocumentationProperty(
                    "response", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"response": True},
        )
        post_doc.add_response(
            400,
            "Invalid request data or person not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "firstname must not be empty"},
        )

        PersonEdit.add_post_documentation(
            post_doc,
            "Edit an existing person. The fields 'nationalities' and 'country' in the location are the 'ISO 3166-1 alpha-2' codes of the respective country. Take a look at the 'CreatePerson/options' endpoint for possible values.",
        )

        merge_doc = EndpointDocumentation(
            "merge",
            "Merge two Person objects into one",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "keep_oid", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "delete_oid", EndpointDocumentationPropertyType.STRING
                    ),
                    Person.openapi_documentation_property(
                        include_id=False, property_name="data"
                    ),
                ],
            ),
        )
        merge_doc.add_response(
            200,
            "Persons were merged successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        merge_doc.add_response(
            400,
            "Invalid request data or person not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "keep_oid and delete_oid must not be none"},
        )
        PersonEdit.add_post_documentation(merge_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "check":
            return {}
        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {
                "editable": [],
                "selectable": [],
                "addable": [],
            }

        return {
            "editable": [
                {
                    "id": "username",
                    "name": "Username",
                    "value": person.username if person.username is not None else "",
                },
                {
                    "id": "title",
                    "name": "Title",
                    "value": person.title if person.title is not None else "",
                },
                {
                    "id": "firstname",
                    "name": "Firstname",
                    "value": person.firstname,
                },
                {
                    "id": "lastname",
                    "name": "Lastname",
                    "value": person.lastname,
                },
                {
                    "id": "email",
                    "name": "Email",
                    "value": person.email,
                },
                {
                    "id": "phone",
                    "name": "Phone",
                    "value": person.phone if person.phone is not None else "",
                },
                {
                    "id": "homepage",
                    "name": "Homepage",
                    "value": person.homepage if person.homepage is not None else "",
                },
                {
                    "id": "orcid",
                    "name": "ORCID",
                    "value": person.orcid if person.orcid is not None else "",
                },
            ],
            "selectable": [
                {
                    "id": "cor",
                    "name": "Country of residence",
                    "value": (
                        {
                            "label": person.location.country.value,
                            "value": person.location.country.name,
                        }
                        if person.location is not None
                        else {"label": "", "value": ""}
                    ),
                    "options": [{"label": c.value, "value": c.name} for c in Country],
                },
            ],
            "addable": [
                {
                    "id": "nationalities",
                    "name": "Nationalities",
                    "values": [
                        {
                            "label": nationality.value,
                            "value": nationality.name,
                        }
                        for nationality in person.nationalities
                    ],
                    "options": [{"label": c.value, "value": c.name} for c in Country],
                }
            ],
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        data: dict[str, Any] | None = None,
        keep_oid: str = None,
        delete_oid: str = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0912,R0913,R0917
        db_manager = DatabaseManager()

        if data is None:
            raise HTTPException(status_code=400, detail="Data must not be none")

        if path == "merge":
            if keep_oid is None or delete_oid is None:
                raise HTTPException(
                    status_code=400, detail="keep_oid and delete_oid must not be none"
                )

            if keep_oid == delete_oid:
                raise HTTPException(
                    status_code=400, detail="keep_oid and delete_oid must not be equal"
                )

            keep_person = db_manager.get_item(Person, oid=keep_oid)
            if keep_person is None:
                raise HTTPException(status_code=400, detail="Person not found")

            delete_person = db_manager.get_item(Person, oid=delete_oid)
            if delete_person is None:
                raise HTTPException(status_code=400, detail="Person not found")

            keep_person.username = data.get("username") or keep_person.username or None
            keep_person.title = data.get("title") or keep_person.title or None
            keep_person.firstname = (
                data.get("firstname", "").strip() or keep_person.firstname
            )
            keep_person.lastname = (
                data.get("lastname", "").strip() or keep_person.lastname
            )
            keep_person.email = data.get("email", "").strip() or keep_person.email
            keep_person.phone = data.get("phone") or keep_person.phone or None
            keep_person.homepage = data.get("homepage") or keep_person.homepage or None
            keep_person.orcid = data.get("orcid") or keep_person.orcid or None

            if "nationalities" in data:
                keep_person.nationalities = [Country[n] for n in data["nationalities"]]

            if "location" in data and data["location"] is not None:
                keep_person.location = Location(
                    country=Country[data["location"]["country"]]
                )
            else:
                keep_person.location = None

            if "identities" in data:
                keep_person.identities = [
                    Identity.load(**i) for i in data["identities"]
                ]

            for project in db_manager.get_items(
                Project,
                search_filter={
                    "$or": [
                        {"principal_investigator_id": delete_oid},
                        {"person_of_contact_id": delete_oid},
                        {"member_ids": delete_oid},
                    ]
                },
            ):
                if project.principal_investigator_id == delete_oid:
                    project.principal_investigator_id = keep_oid
                if project.person_of_contact_id == delete_oid:
                    project.person_of_contact_id = keep_oid
                if delete_oid in project.member_ids:
                    project.member_ids = [
                        keep_oid if m == delete_oid else m for m in project.member_ids
                    ]
                db_manager.add_item(project)

            for p in (
                db_manager.get_items(
                    Project, search_filter={"compute_projects.member_ids": delete_oid}
                )
                or []
            ):
                for cp in p.compute_projects:
                    if delete_oid in cp.member_ids:
                        cp.member_ids = [
                            keep_oid if m == delete_oid else m for m in cp.member_ids
                        ]
                db_manager.add_item(p)

            for key in db_manager.get_items(
                SSHKey, search_filter={"person_oid": delete_oid}
            ):
                key.person_oid = keep_oid
                db_manager.add_item(key)

            db_manager.add_item(keep_person)
            db_manager.delete_item(delete_person)

            return {"result": True}

        required_fields = ("firstname", "lastname", "email")
        for field in required_fields:
            if field not in data or data[field] is None:
                raise HTTPException(status_code=400, detail=f"{field} must not be none")

            value = data[field]
            if not isinstance(value, str) or len(value.strip()) == 0:
                raise HTTPException(
                    status_code=400, detail=f"{field} must not be empty"
                )

        person = db_manager.get_item(Person, oid=path)
        if person is None:
            raise HTTPException(status_code=400, detail="Person cannot be none")

        if "username" in data:
            if data["username"] == "":
                person.username = None
            else:
                person.username = data["username"]

        if "title" in data:
            if data["title"] == "":
                person.title = None
            else:
                person.title = data["title"]

        person.firstname = data["firstname"].strip()

        person.lastname = data["lastname"].strip()

        person.email = data["email"].strip()

        if "phone" in data:
            if data["phone"] == "":
                person.phone = None
            else:
                person.phone = data["phone"]

        if "homepage" in data:
            if data["homepage"] == "":
                person.homepage = None
            else:
                person.homepage = data["homepage"]

        if "orcid" in data:
            if data["orcid"] == "":
                person.orcid = None
            else:
                person.orcid = data["orcid"]

        if "nationalities" in data:
            if data["nationalities"] == "":
                person.nationalities = []
            else:
                person.nationalities = [Country[item] for item in data["nationalities"]]

        if "cor" in data:
            if data["cor"] == "":
                person.location = None
            else:
                person.location = Location(country=Country[data["cor"]])

        if "location" in data:
            if data["location"] is None:
                person.location = None
            elif "country" in data["location"]:
                if data["location"]["country"] == "":
                    person.location = None
                else:
                    person.location = Location(
                        country=Country[data["location"]["country"]]
                    )

        oid = db_manager.add_item(person)
        if oid is None:
            return {"response": False}
        return {"response": True}
