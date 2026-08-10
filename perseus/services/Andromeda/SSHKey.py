from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Person, SSHKey

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from ..BaseService import BaseService
from ..SSHKeyManager import SSHKeyManager
from ...security import get_user_from_headers


class SSHKeyService(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/SSHKey"

    @classmethod
    def initialize(cls):
        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        get_doc = EndpointDocumentation("", "Get SSH keys for the current user")
        get_doc.add_response(
            200,
            "SSH keys were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "items",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=SSHKey.openapi_documentation_property(),
                )
            ],
            {"items": []},
        )
        get_doc.add_response(403, "Forbidden", error_response, {"detail": "Forbidden"})
        get_doc.add_response(
            404,
            "User or endpoint not found",
            error_response,
            {"detail": "User not found"},
        )

        post_doc = EndpointDocumentation("", "Add an SSH key for the current user")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "pub_ssh_key",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "invalid_at",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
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
        post_doc.add_response(403, "Forbidden", error_response, {"detail": "Forbidden"})
        post_doc.add_response(
            404,
            "User or endpoint not found",
            error_response,
            {"detail": "User not found"},
        )

        delete_doc = EndpointDocumentation(
            "{ssh_key_oid}", "Delete an SSH key for the current user"
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "ssh_key_oid",
                description="The object id of the SSH key to delete",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        delete_doc.add_response(
            200,
            "SSH key was deleted successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        delete_doc.add_response(
            403, "Forbidden", error_response, {"detail": "Forbidden"}
        )
        delete_doc.add_response(
            404,
            "User or SSH key not found",
            error_response,
            {"detail": "SSH key not found"},
        )

        SSHKeyService.add_get_documentation(get_doc)
        SSHKeyService.add_post_documentation(post_doc)
        SSHKeyService.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if path != "":
            raise HTTPException(status_code=404, detail="Not found")

        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        return SSHKeyManager.handle_get(str(user.db_id))

    @classmethod
    def handle_post(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        name: str | None = None,
        pub_ssh_key: str | None = None,
        invalid_at: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path != "":
            raise HTTPException(status_code=404, detail="Not found")

        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        return SSHKeyManager.handle_post(
            path="add",
            name=name,
            pub_ssh_key=pub_ssh_key,
            person_oid=str(user.db_id),
            invalid_at=invalid_at,
        )

    @classmethod
    def handle_delete(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        ssh_key = db_manager.get_item(SSHKey, oid=path)
        if ssh_key is None or ssh_key.person_oid != str(user.db_id):
            raise HTTPException(status_code=404, detail="SSH key not found")
        return SSHKeyManager.handle_delete(path)
