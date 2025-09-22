from typing import Any

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    Country,
    Person,
    Location,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class PersonCreate(BaseService):
    @classmethod
    def initialize(cls):
        PersonCreate.add_permission(CoreRoleName.OWNER)
        PersonCreate.add_frontend_menu_item("Create Person", "PersonAdd")
        get_doc = EndpointDocumentation("options", "Get country options")
        get_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "countries",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "label", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value", EndpointDocumentationPropertyType.STRING
                            ),
                        ],
                    ),
                )
            ],
            {
                "countries": [
                    {"label": "Germany", "value": "DE"},
                    {"label": "Austria", "value": "AT"},
                ]
            },
        )
        post_doc = EndpointDocumentation("create", "Create Person")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "username",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "firstname",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "lastname",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "email",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "phone",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "homepage",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "nationalities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "cor",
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

        PersonCreate.add_get_documentation(
            get_doc,
            "Fetch possible values for fields 'nationalities' and 'cor' (country of residence). The value for each country is the 'ISO 3166-1 alpha-2' code of the country.",
        )
        PersonCreate.add_post_documentation(post_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "options":
            return {"countries": [{"label": c.value, "value": c.name} for c in Country]}
        return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        username: str | None = None,
        title: str | None = None,
        firstname: str | None = None,
        lastname: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        homepage: str | None = None,
        nationalities: list[str] | None = None,
        cor: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0913,R0917
        if path == "create":
            db_manager = DatabaseManager()
            person = Person(
                username=username if username != "" else None,
                title=title if title != "" else None,
                firstname=firstname,
                lastname=lastname,
                email=email,
                phone=phone if phone != "" else None,
                homepage=homepage if homepage != "" else None,
                nationalities=(
                    [Country[n] for n in nationalities]
                    if nationalities is not None
                    else []
                ),
            )
            if cor is not None and cor != "":
                person.location = Location(country=Country[cor])
            oid = db_manager.add_item(person)
            if oid is None:
                return {"oid": None}
            return {"oid": str(oid)}
        return {}
