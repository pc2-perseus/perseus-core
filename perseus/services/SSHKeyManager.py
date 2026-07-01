from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Person, SSHKey
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.security import CoreRoleName

from .BaseService import BaseService


class SSHKeyManager(BaseService):
    @staticmethod
    def _normalize_datetime(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @classmethod
    def _is_valid_key(cls, ssh_key: SSHKey) -> bool:
        if ssh_key.invalid_at is None:
            return True
        return cls._normalize_datetime(ssh_key.invalid_at) > datetime.now(
            tz=timezone.utc
        )

    @classmethod
    def initialize(cls):
        SSHKeyManager.add_permission(CoreRoleName.OWNER)

        get_doc = EndpointDocumentation(
            "{person_oid}",
            "Fetch all valid SSH keys for a specific person",
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="person_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="Person ObjectId",
            )
        )
        get_doc.add_response(
            200,
            "SSH keys were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "pub_ssh_keys",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=SSHKey.openapi_documentation_property(),
                )
            ],
            {
                "pub_ssh_keys": [
                    {
                        "_id": "67ca9f4b7f9f52f6b33d3059",
                        "name": "main-laptop",
                        "pub_ssh_key": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIexample",
                        "created_at": "2026-03-04T11:43:00+00:00",
                        "invalid_at": None,
                        "person_oid": "67ca9f4b7f9f52f6b33d3010",
                    }
                ]
            },
        )
        get_doc.add_response(404, "Person not found")

        post_doc = EndpointDocumentation(
            "add",
            "Add a new SSH key",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "name", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "pub_ssh_key", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "person_oid", EndpointDocumentationPropertyType.STRING
                    ),
                    EndpointDocumentationProperty(
                        "invalid_at",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        post_doc.add_response(
            200,
            "SSH key was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_doc.add_response(400, "Missing body parameter or invalid datetime format")
        post_doc.add_response(404, "Person not found")
        post_doc.add_response(
            409, "SSH key with this name already exists for person"
        )

        delete_doc = EndpointDocumentation("{sshkey_oid}", "Invalidate an SSH key")
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                name="sshkey_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="SSH key ObjectId",
            )
        )
        delete_doc.add_response(
            200,
            "SSH key was invalidated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        delete_doc.add_response(404, "SSH key not found")

        SSHKeyManager.add_get_documentation(get_doc)
        SSHKeyManager.add_post_documentation(post_doc)
        SSHKeyManager.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        person_oid = path
        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

        ssh_keys = db_manager.get_items(
            SSHKey,
            search_filter={"person_oid": str(person.db_id)},
        )
        if ssh_keys is None:
            ssh_keys = []

        return {
            "pub_ssh_keys": [
                key.json_repr() for key in ssh_keys if cls._is_valid_key(key)
            ]
        }

    @classmethod
    def handle_post(
            cls,
            path: str,
            name: str | None = None,
            pub_ssh_key: str | None = None,
            person_oid: str | None = None,
            invalid_at: str | None = None,
            **kwargs,
    ) -> dict[str, Any]:
        if path != "add":
            return {"result": None}

        if name is None or person_oid is None or pub_ssh_key is None:
            raise HTTPException(status_code=400, detail="Missing body parameter")

        db_manager = DatabaseManager()
        person = db_manager.get_item(Person, oid=person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found")

        existing_keys = db_manager.get_items(
            SSHKey,
            search_filter={"name": name, "person_oid": str(person.db_id)},
        )
        if existing_keys is None:
            existing_keys = []
        if any(cls._is_valid_key(existing_key) for existing_key in existing_keys):
            raise HTTPException(
                status_code=409,
                detail="SSH key with this name already exists for person",
            )

        if invalid_at is not None:
            try:
                invalid_at = datetime.fromisoformat(invalid_at)
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail="Invalid datetime format")

        oid = db_manager.add_item(
            SSHKey(
                name=name,
                pub_ssh_key=pub_ssh_key,
                created_at=datetime.now(tz=timezone.utc),
                invalid_at=invalid_at,
                person_oid=str(person.db_id),
            )
        )

        return {"result": oid is not None}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        ssh_key = db_manager.get_item(SSHKey, oid=path)
        if ssh_key is None:
            raise HTTPException(status_code=404, detail="SSH key not found")

        ssh_key.invalid_at = datetime.now(tz=timezone.utc)
        result = db_manager.add_item(ssh_key)

        return {"result": result is not None}
