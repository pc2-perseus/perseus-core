from typing import Any

from perseus.security import CoreRoleName
from perseus.datamanager import DatabaseManager, Country, Location, Person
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
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "response", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"response": True},
        )

        PersonEdit.add_post_documentation(
            post_doc,
            "Edit an existing person. The fields 'nationalities' and 'country' in the location are the 'ISO 3166-1 alpha-2' codes of the respective country. Take a look at the 'CreatePerson/options' endpoint for possible values.",
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "check":
            return {}
        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {}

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
                    "value": person.phone if person.username is not None else "",
                },
                {
                    "id": "homepage",
                    "name": "Homepage",
                    "value": person.homepage if person.username is not None else "",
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
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0912,R0913,R0917
        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {"response": False}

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

        if "firstname" in data:
            person.firstname = data["firstname"]

        if "lastname" in data:
            person.lastname = data["lastname"]

        if "email" in data:
            person.email = data["email"]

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
