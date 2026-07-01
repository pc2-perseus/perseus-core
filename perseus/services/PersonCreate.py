import datetime
from typing import Any, TypedDict

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from ..datamanager.Identity import Identity


class IdentityDict(TypedDict):
    external_id: str
    provider: str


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
            "Country options were retrieved successfully",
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
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "cor",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "orcid",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "identities",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "external_id",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "provider",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                        ],
                    ),
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Person was created successfully",
            [
                EndpointDocumentationProperty(
                "oid",
                EndpointDocumentationPropertyType.STRING,
                EndpointDocumentationPropertyType.NULL,
            )
            ],
            {"oid": "6727c30638a62c9a1db7e40c"},
        )
        post_doc.add_response(
            400,
            "An identity with this provider already exists",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "An identity with this provider already exists"},
        )
        post_doc.add_response(
            409,
            "An identity with this external_id already exists",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "An identity with this external_id already exists"},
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
        return {"items": []}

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
        identities: list[IdentityDict] | None = None,
        cor: str | None = None,
        orcid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0913,R0917
        if path == "create":

            # check duplicate identity providers in request
            if identities is not None:
                provider_set = set()
                for identity in identities:
                    if identity["provider"] in provider_set:
                        raise HTTPException(
                            status_code=400,
                            detail="An identity with this provider already exists",
                        )
                    provider_set.add(identity["provider"])

            db_manager = DatabaseManager()
            person = Person(
                username=username if username != "" else None,
                title=title if title != "" else None,
                firstname=firstname,
                lastname=lastname,
                email=email,
                phone=phone if phone != "" else None,
                homepage=homepage if homepage != "" else None,
                orcid=orcid if orcid != "" else None,
                nationalities=(
                    [Country[n] for n in nationalities]
                    if nationalities is not None
                    else []
                ),
                identities=(
                    [
                        Identity(
                            external_id=identity["external_id"],
                            provider=identity["provider"],
                            linked_at=datetime.datetime.now(),
                        )
                        for identity in identities
                    ]
                    if identities is not None
                    else []
                ),
            )
            if cor is not None and cor != "":
                person.location = Location(country=Country[cor])
            try:
                oid = db_manager.add_item(person)
            except DuplicateKeyError:
                raise HTTPException(
                    status_code=409,
                    detail="An identity with this external_id already exists",
                )
            
            if oid is None:
                return {"oid": None}
            return {"oid": str(oid)}
            
        return {"oid": None}
