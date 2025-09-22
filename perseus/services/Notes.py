from typing import Any, Annotated
from fastapi import Cookie

from perseus.security import CoreRoleName, get_token_username
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.datamanager import DatabaseManager, Project
from perseus.state_machine import Event

from .BaseService import BaseService


class Notes(BaseService):
    @classmethod
    def initialize(cls):
        Notes.add_permission(CoreRoleName.OWNER)
        Notes.add_permission(CoreRoleName.FORMAL_REVIEWER)
        Notes.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        Notes.add_permission(CoreRoleName.REVIEW_MANAGER)
        Notes.add_permission(CoreRoleName.SUPPORT_L1)
        Notes.add_permission(CoreRoleName.SUPPORT_L2)
        Notes.add_permission(CoreRoleName.SUPPORT_L3)
        Notes.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        Notes.add_permission(CoreRoleName.CLUSTER_ADMIN)

        post_doc = EndpointDocumentation("notes", "Add new note to project")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "note", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        Notes.add_post_documentation(post_doc)

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_oid: str | None = None,
        note: str | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs
    ) -> dict[str, Any]:
        if path == "add":
            if fastapi_session is None:
                return {"result": False}
            token_username = get_token_username(fastapi_session)
            if token_username is None:
                return {"result": False}
            if project_oid is None or note is None:
                return {"result": False}
            db_manager = DatabaseManager()
            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"result": False}
            project.state_machine.add_event(
                Event("NOTE", value="NOTE", comment=note, by=token_username)
            )
            return {"result": db_manager.add_item(project) is not None}
        return {"result": False}
