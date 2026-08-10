import re

from fastapi import HTTPException

from typing import Any

from perseus.datamanager import DatabaseManager, Person, Project, Institute, Country
from perseus.states.Andromeda import Andromeda
from perseus.state_machine import StateMachine, StateMachineJSONEncoder, Path

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ..BaseService import BaseService
from ..ProjectCreate import ProjectCreate
from ...security import get_user_from_headers

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ORCID_REGEX = re.compile(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]")


def _validate_orcid(orcid: Any) -> str:
    """Type-check, normalise, and validate an ORCID iD, returning the
    normalised value. Raises HTTPException(400) if it is not a valid ORCID iD.

    The trailing check digit follows the ISO 7064 11,2 scheme.
    See https://support.orcid.org/hc/en-us/articles/360006897674-Structure-of-the-ORCID-Identifier
    """
    if not isinstance(orcid, str):
        raise HTTPException(status_code=400, detail="Invalid ORCID")

    orcid = orcid.strip().upper()
    if ORCID_REGEX.fullmatch(orcid) is None:
        raise HTTPException(status_code=400, detail="Invalid ORCID")

    digits = orcid.replace("-", "")
    total = 0
    for char in digits[:-1]:
        total = (total + int(char)) * 2
    result = (12 - total % 11) % 11
    expected = "X" if result == 10 else str(result)
    if expected != digits[-1]:
        raise HTTPException(status_code=400, detail="Invalid ORCID")

    return orcid


class User(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/user"

    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_current_doc = EndpointDocumentation("", "Get the current user")
        get_current_doc.add_response(
            200,
            "Current user was retrieved successfully",
            [Person.openapi_documentation_property()],
            {
                "_id": "6735c0d3594ba1e5b022def0",
                "username": "mamu",
                "firstname": "Max",
                "lastname": "Mustermann",
                "email": "max.mustermann@example.com",
            },
        )
        get_current_doc.add_response(
            404,
            "No user was defined in the header or user not found",
            error_response,
            {"detail": "User not found"},
        )

        get_search_doc = EndpointDocumentation("search", "Search user by username")
        get_search_doc.add_parameter(
            EndpointDocumentationParameter(
                "username",
                description="The username to search for",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_search_doc.add_response(
            200,
            "User was retrieved successfully",
            [Person.openapi_documentation_property()],
            {
                "_id": "6735c0d3594ba1e5b022def0",
                "username": "mamu",
                "firstname": "Max",
                "lastname": "Mustermann",
                "email": "max.mustermann@example.com",
            },
        )
        get_search_doc.add_response(
            400,
            "Missing query parameter",
            error_response,
            {"detail": "Missing query parameter 'username'"},
        )
        get_search_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )

        post_affiliation_doc = EndpointDocumentation(
            "update/affiliation", "Update current user's affiliation"
        )
        post_affiliation_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "affiliation_oid", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_affiliation_doc.add_response(
            200,
            "User affiliation was updated successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        post_affiliation_doc.add_response(
            400,
            "Missing body parameter",
            error_response,
            {"detail": "Missing body parameter"},
        )
        post_affiliation_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_affiliation_doc.add_response(
            404,
            "User or affiliation not found",
            error_response,
            {"detail": "Affiliation not found"},
        )

        post_nationalities_doc = EndpointDocumentation(
            "update/nationalities", "Update current user's nationalities"
        )
        post_nationalities_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "nationalities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
            ],
        )
        post_nationalities_doc.add_response(
            200,
            "User nationalities were updated successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        post_nationalities_doc.add_response(
            400,
            "Missing body parameter",
            error_response,
            {"detail": "Missing body parameter"},
        )
        post_nationalities_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_nationalities_doc.add_response(
            404,
            "User or nationality not found",
            error_response,
            {"detail": "Nationality not found"},
        )

        post_email_doc = EndpointDocumentation(
            "update/email", "Update current user's email address"
        )
        post_email_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "email", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_email_doc.add_response(
            200,
            "User email was updated successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        post_email_doc.add_response(
            400,
            "Missing body parameter or invalid email address",
            error_response,
            {"detail": "Invalid email address"},
        )
        post_email_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )

        post_orcid_doc = EndpointDocumentation(
            "update/orcid", "Update current user's ORCID iD"
        )
        post_orcid_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "orcid", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_orcid_doc.add_response(
            200,
            "User ORCID was updated successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        post_orcid_doc.add_response(
            400,
            "Missing body parameter or invalid ORCID",
            error_response,
            {"detail": "Invalid ORCID"},
        )
        post_orcid_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )

        User.add_get_documentation(get_current_doc)
        User.add_get_documentation(get_search_doc)
        User.add_post_documentation(post_affiliation_doc)
        User.add_post_documentation(post_nationalities_doc)
        User.add_post_documentation(post_email_doc)
        User.add_post_documentation(post_orcid_doc)

    @classmethod
    def handle_get(
        cls,
        path: str,
        username: str | None = None,
        headers: dict[str, str] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "search":
            if username is None:
                raise HTTPException(
                    status_code=400, detail="Missing query parameter 'username'"
                )

            db_manager = DatabaseManager()
            user = db_manager.get_item(Person, search_filter={"username": username})

            if user is None:
                raise HTTPException(status_code=404, detail="User not found")

            return user.json_repr()

        if path == "":
            user = get_user_from_headers(headers)
            if user is None:
                raise HTTPException(status_code=403, detail="Forbidden")

            return user.json_repr()

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_post(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        affiliation_oid: str | None = None,
        nationalities: list[str] | None = None,
        email: str | None = None,
        orcid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        if path == "update/affiliation":
            if affiliation_oid is None:
                raise HTTPException(status_code=400, detail="Missing body parameter")

            institute = db_manager.get_item(Institute, oid=affiliation_oid)
            if institute is None:
                raise HTTPException(status_code=404, detail="Affiliation not found")

            user.affiliation_oid = str(institute.db_id)
            db_manager.add_item(user)
            return {
                "success": True,
            }

        if path == "update/nationalities":
            if nationalities is None:
                raise HTTPException(status_code=400, detail="Missing body parameter")

            for nationality in nationalities:
                if nationality not in [c.name for c in Country]:
                    raise HTTPException(status_code=404, detail="Nationality not found")

            user.nationalities = [c for c in Country if c.name in nationalities]
            db_manager.add_item(user)
            return {
                "success": True,
            }

        if path == "update/email":
            if email is None:
                raise HTTPException(status_code=400, detail="Missing body parameter")

            if not isinstance(email, str):
                raise HTTPException(status_code=400, detail="Invalid email address")

            email = email.strip().lower()
            if EMAIL_REGEX.match(email) is None:
                raise HTTPException(status_code=400, detail="Invalid email address")

            user.email = email
            db_manager.add_item(user)
            return {
                "success": True,
            }

        if path == "update/orcid":
            if orcid is None:
                raise HTTPException(status_code=400, detail="Missing body parameter")

            user.orcid = _validate_orcid(orcid)
            db_manager.add_item(user)
            return {
                "success": True,
            }

        return {"result": False}
