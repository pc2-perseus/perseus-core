from datetime import datetime, timezone
from typing import Any

from perseus.logger import production_logger

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from perseus.datamanager import DatabaseManager, Person
from perseus.datamanager import Identity
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName
from perseus.services import BaseService


class PersonIdentity(BaseService):
    @classmethod
    def initialize(cls):
        PersonIdentity.add_permission(CoreRoleName.OWNER)

        # GET /{person_id}
        get_doc = EndpointDocumentation("{person_id}", "List identities for a person")
        get_doc.add_response(
            200,
            "Identities retrieved successfully",
            properties=[
                EndpointDocumentationProperty(
                    "identities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Identity.openapi_documentation_property(
                        include_id=False,
                        include_files=False,
                        include_file_tags=False,
                    ),
                ),
            ],
            example={
                "identities": [
                    {
                        "external_id": "ext-001",
                        "provider": "github",
                        "linked_at": "2026-01-01T12:00:00",
                    }
                ],
            },
        )
        get_doc.add_response(404, "No person_id provided or person not found")
        PersonIdentity.add_get_documentation(
            get_doc,
            "Returns all external identities linked to the given person.",
        )

        # POST /link
        post_doc = EndpointDocumentation("link", "Link a new identity to a person")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "person_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "external_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "provider",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Identity linked successfully",
            properties=[
                EndpointDocumentationProperty(
                    "oid", EndpointDocumentationPropertyType.STRING
                )
            ],
            example={"oid": "6727c30638a62c9a1db7e40c"},
        )
        post_doc.add_response(400, "Missing required fields")
        post_doc.add_response(404, "Person not found")
        post_doc.add_response(
            409,
            "Conflict — external_id already linked to another person, or provider already linked to this person",
        )
        post_doc.add_response(500, "Failed to add identity")
        PersonIdentity.add_post_documentation(
            post_doc,
            "Links a new external identity to an existing person. "
            "linked_at is always set server-side and must not be provided by the caller.",
        )

        # POST /replace
        replace_doc = EndpointDocumentation(
            "replace", "Replace an existing identity's external ID"
        )

        replace_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    field,
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                )
                for field in (
                    "person_id",
                    "provider",
                    "old_external_id",
                    "new_external_id",
                )
            ],
        )

        replace_doc.add_response(
            200,
            "Identity replaced successfully",
            properties=[
                EndpointDocumentationProperty(
                    "oid", EndpointDocumentationPropertyType.STRING
                )
            ],
            example={"oid": "6727c30638a62c9a1db7e40c"},
        )

        replace_doc.add_response(400, "Missing required fields")
        replace_doc.add_response(404, "Person or identity not found")
        replace_doc.add_response(
            409,
            "An identity with this external_id already exists on another person",
        )
        replace_doc.add_response(500, "Failed to replace identity")

        PersonIdentity.add_post_documentation(
            replace_doc,
            "Replaces the external ID of an existing identity without removing it. "
            "Other identities remain unchanged. "
            "linked_at is updated server-side when the external ID changes.",
        )

        # DELETE /unlink
        delete_doc = EndpointDocumentation("unlink", "Unlink an identity from a person")
        delete_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "person_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "provider",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        delete_doc.add_response(
            200,
            "Identity unlinked successfully",
            properties=[
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            example={"result": True},
        )
        delete_doc.add_response(400, "Missing required fields")
        delete_doc.add_response(404, "No person_id provided or person not found")
        delete_doc.add_response(409, "Cannot unlink the last identity")
        delete_doc.add_response(500, "Failed to unlink identity")
        PersonIdentity.add_delete_documentation(
            delete_doc,
            "Removes the identity for the given provider from the person's identities. "
            "Rejected if it is the person's last identity.",
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "":
            raise HTTPException(status_code=404, detail="No person_id provided")

        person_id = path

        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=person_id)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

        return {
            "identities": [identity.json_repr() for identity in person.identities],
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        person_id: str | None = None,
        external_id: str | None = None,
        provider: str | None = None,
        old_external_id: str | None = None,
        new_external_id: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "link":
            if person_id is None or external_id is None or provider is None:
                raise HTTPException(status_code=400, detail="Missing required fields")

            db_manager = DatabaseManager()

            person = db_manager.get_item(Person, oid=person_id)
            if person is None:
                raise HTTPException(status_code=404, detail="Person not found")

            for identity in person.identities:
                if identity.provider == provider:
                    raise HTTPException(
                        status_code=409,
                        detail="Identity for this provider already exists",
                    )

            person.identities.append(
                Identity(
                    external_id=external_id,
                    provider=provider,
                    linked_at=datetime.now(timezone.utc),
                )
            )

            try:
                oid = db_manager.add_item(person)
            except DuplicateKeyError:
                raise HTTPException(
                    status_code=409,
                    detail="An identity with this external_id already exists on another person",
                )

            if oid is None:
                raise HTTPException(status_code=500, detail="Failed to add identity")

            return {"oid": str(oid)}

        elif path == "replace":
            required_fields = {
                "person_id": person_id,
                "provider": provider,
                "old_external_id": old_external_id,
                "new_external_id": new_external_id,
            }

            missing_fields = [
                field for field, value in required_fields.items() if value is None
            ]

            if missing_fields:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required fields: {', '.join(missing_fields)}",
                )

            db_manager = DatabaseManager()
            person = db_manager.get_item(Person, oid=person_id)

            if person is None:
                raise HTTPException(
                    status_code=404,
                    detail="Person not found",
                )

            identity = next(
                (
                    identity
                    for identity in person.identities
                    if identity.provider == provider
                    and identity.external_id == old_external_id
                ),
                None,
            )

            if identity is None:
                raise HTTPException(
                    status_code=404,
                    detail="Identity not found",
                )

            if old_external_id == new_external_id:
                return {"oid": person_id}

            identity.external_id = new_external_id
            identity.linked_at = datetime.now(timezone.utc)

            try:
                oid = db_manager.add_item(person)
            except DuplicateKeyError as exc:
                raise HTTPException(
                    status_code=409,
                    detail="An identity with this external_id already exists on another person",
                ) from exc
            except Exception as exc:
                production_logger.exception(
                    "Failed to replace identity for person %s",
                    person_id,
                )
                raise HTTPException(
                    status_code=500,
                    detail="Failed to replace identity",
                ) from exc

            if oid is None:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to replace identity",
                )

            production_logger.info(
                "Replaced identity for person %s: provider=%s, "
                "old_external_id=%s, new_external_id=%s",
                person_id,
                provider,
                old_external_id,
                new_external_id,
            )

            return {"oid": str(oid)}

        else:
            raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_delete(
        cls,
        path: str,
        person_id: str | None = None,
        provider: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path != "unlink":
            raise HTTPException(status_code=404, detail="Not found")

        if person_id is None or provider is None:
            raise HTTPException(status_code=400, detail="Missing required fields")

        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=person_id)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

        identity = next((i for i in person.identities if i.provider == provider), None)
        if identity is None:
            raise HTTPException(
                status_code=404, detail="Identity for provider not found"
            )

        if len(person.identities) == 1:
            raise HTTPException(status_code=409, detail="Cannot unlink last identity")

        person.identities.remove(identity)
        oid = db_manager.add_item(person)

        if oid is None:
            raise HTTPException(status_code=500, detail="Failed to unlink identity")

        return {"result": True}
