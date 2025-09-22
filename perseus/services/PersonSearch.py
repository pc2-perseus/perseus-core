from typing import Any
from datetime import datetime

from perseus.datamanager import (
    DatabaseManager,
    Person,
    Cluster,
    Project,
    Organization,
    Institute,
    Resource,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService
from ..documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationParameter,
    EndpointDocumentationPropertyType,
)


class PersonSearch(BaseService):
    @classmethod
    def initialize(cls):
        PersonSearch.add_permission(CoreRoleName.OWNER)
        PersonSearch.add_permission(CoreRoleName.FORMAL_REVIEWER)
        PersonSearch.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        PersonSearch.add_permission(CoreRoleName.REVIEW_MANAGER)
        PersonSearch.add_permission(CoreRoleName.SUPPORT_L1)
        PersonSearch.add_permission(CoreRoleName.SUPPORT_L2)
        PersonSearch.add_permission(CoreRoleName.SUPPORT_L3)
        PersonSearch.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        PersonSearch.add_permission(CoreRoleName.PRIVACY_MANAGER)
        PersonSearch.add_frontend_menu_item("Person Search", "PersonSearch")

        get_search_doc = EndpointDocumentation("search", "Search for persons")
        get_search_doc.add_parameter(
            EndpointDocumentationParameter(
                "search",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "Search term to find a person",
            )
        )
        get_search_doc.add_response(
            200,
            "Search was completed successfully",
            properties=[
                EndpointDocumentationProperty(
                    "persons",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[Person.openapi_documentation_property()],
                )
            ],
            example={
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
                ]
            },
        )

        PersonSearch.add_get_documentation(
            get_search_doc,
            "The person search searches for the search term in the firstname and lastname of every person in PERSEUS.",
        )

    @classmethod
    def handle_get(
        cls, path: str, search: str | None = None, **kwargs
    ) -> dict[str, Any]:
        if path == "check":
            return {}
        if path == "search":
            results = []
            if search is not None:
                db_manager = DatabaseManager()
                all_persons = db_manager.get_items(Person)
                if all_persons is not None:
                    for person in all_persons:
                        if search.lower() in person.full_name().lower():
                            results.append(person.json_repr())
            return {"persons": results}
        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {"person": None}
        return {"person": person.json_repr()}
