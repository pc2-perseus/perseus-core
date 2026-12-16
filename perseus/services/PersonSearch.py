from typing import Any

from perseus.datamanager import (
    DatabaseManager,
    FrontendMenuItem,
    Person,
    Role,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService
from ..documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationParameter,
    EndpointDocumentationPropertyType,
)

PERSON_SEARCH_READ_ROLES = (
    CoreRoleName.EXPORT_CONTROL_MANAGER,
    CoreRoleName.ALLOCATION_BOARD_DELEGATE,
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
        db_manager = DatabaseManager()
        roles = db_manager.get_items(
            Role,
            search_filter={
                "name": {
                    "$in": [role_name.value for role_name in PERSON_SEARCH_READ_ROLES]
                }
            },
        )
        if roles is None:
            raise RuntimeError("Could not fetch Person Search read roles")

        for role in roles:
            role.add_permission("GET", "/service/PersonSearch/*")

        if roles and len(db_manager.update_items(Role, roles)) != len(roles):
            raise RuntimeError("Could not save Person Search read permissions")

        # Person Details routes are generated from this menu item. Reading a
        # person requires GET access, without granting modification permissions.
        menu_item = db_manager.get_item(
            FrontendMenuItem, search_filter={"id": "PersonSearch"}
        )
        if menu_item is None:
            menu_item = FrontendMenuItem(id="PersonSearch", name="Person Search")
        menu_item.name = "Person Search"
        menu_item.icon = "PersonSearch"
        menu_item.keyword = "service"
        menu_item.required_permissions.clear()
        menu_item.add_required_permission("GET", "/service/PersonSearch/*")
        if db_manager.add_item(menu_item) is None:
            raise RuntimeError("Could not save Person Search menu item")

        get_check_doc = EndpointDocumentation(
            "check", "Check person search service availability"
        )
        get_check_doc.add_response(
            200,
            "Person search service check completed successfully",
            [],
            {},
        )
        PersonSearch.add_get_documentation(get_check_doc)

        get_person_doc = EndpointDocumentation("{person_id}", "Get a person by id")
        get_person_doc.add_parameter(
            EndpointDocumentationParameter(
                "person_id",
                "path",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the person",
                required=True,
            )
        )
        get_person_doc.add_response(
            200,
            "Person was retrieved successfully",
            [
                Person.openapi_documentation_property(
                    accept_null=True,
                    property_name="person",
                )
            ],
            {
                "person": {
                    "_id": "68b15a9a40270bcb2d90e0ca",
                    "username": "Victoria.Johnson",
                    "title": "Dr.",
                    "firstname": "Victoria",
                    "lastname": "Johnson",
                    "email": "Victoria.Johnson@mail-provider.com",
                    "phone": None,
                    "homepage": "https://example-university.com/person/Victoria-Johnson",
                    "nationalities": ["SE"],
                    "location": None,
                }
            },
        )
        PersonSearch.add_get_documentation(get_person_doc)

        get_search_doc = EndpointDocumentation("search", "Search for persons")
        get_search_doc.add_parameter(
            EndpointDocumentationParameter(
                "search",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "Search term to find a person",
            )
        )
        get_search_doc.add_parameter(
            EndpointDocumentationParameter(
                "external_id",
                "query",
                EndpointDocumentationPropertyType.STRING,
                "External identity ID to look up a person by. Takes precedence over the search parameter.",
            )
        )
        get_search_doc.add_response(
            200,
            "Search was completed successfully",
            properties=[
                EndpointDocumentationProperty(
                    "persons",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=Person.openapi_documentation_property(),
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
                        "phone": None,
                        "homepage": "https://example-university.com/person/Victoria-Johnson",
                        "nationalities": ["SE"],
                        "location": None,
                    },
                    {
                        "_id": "68b15a9a40270bcb2d90e0cc",
                        "files": {},
                        "file_tags": {},
                        "username": "Elijah.Anderson",
                        "title": None,
                        "firstname": "Elijah",
                        "lastname": "Anderson",
                        "email": "Elijah.Anderson@mail-provider.com",
                        "phone": None,
                        "homepage": "https://example-university.com/person/Elijah-Anderson",
                        "nationalities": ["DK"],
                        "location": None,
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
        cls,
        path: str,
        search: str | None = None,
        external_id: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "check":
            return {}

        if path == "search":
            if search is None and external_id is None:
                return {"persons": []}

            db_manager = DatabaseManager()

            # external_id takes precedence before search
            if external_id is not None:
                person = db_manager.get_item(
                    Person, None, {"identities.external_id": external_id}
                )
                if person is None:
                    return {"persons": None}
                return {"persons": [person.json_repr()]}
            if search is not None:
                db_results = db_manager.get_items(
                    Person,
                    search_filter={
                        "$or": [
                            {
                                "$expr": {
                                    "$regexMatch": {
                                        "input": {
                                            "$concat": [
                                                {"$ifNull": ["$title", ""]},
                                                " ",
                                                {"$ifNull": ["$firstname", ""]},
                                                " ",
                                                {"$ifNull": ["$lastname", ""]},
                                            ]
                                        },
                                        "regex": search,
                                        "options": "i",
                                    }
                                }
                            },
                            {"username": {"$regex": search, "$options": "i"}},
                            {"email": {"$regex": search, "$options": "i"}},
                        ]
                    },
                )
                if db_results is None:
                    return {"persons": []}
                return {"persons": [person.json_repr() for person in db_results]}

        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {"person": None}
        return {"person": person.json_repr()}
