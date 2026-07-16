from typing import Any, Annotated
from fastapi import Cookie, HTTPException, status
from datetime import datetime

from perseus.security import CoreRoleName, get_token_username
from perseus.datamanager import DatabaseManager, Project, Resource, Cluster
from perseus.state_machine import Event

from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class GrantedResourceChanges(BaseService):
    @classmethod
    def initialize(cls):
        GrantedResourceChanges.add_permission(CoreRoleName.OWNER)
        GrantedResourceChanges.add_permission(CoreRoleName.ALLOCATION_BOARD_MEMBER)
        GrantedResourceChanges.add_permission(CoreRoleName.ALLOCATION_BOARD_CHAIR)
        GrantedResourceChanges.add_permission(CoreRoleName.ALLOCATION_BOARD_DELEGATE)

        post_doc = EndpointDocumentation(
            "{project_oid}",
            "Update granted resource values for a project",
        )

        post_doc.add_parameter(
            EndpointDocumentationParameter(
                name="project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="The object id of the project whose granted resources should be updated.",
            )
        )

        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "updated_resource_values",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "resource_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "compute_project_id",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "start", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "end", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value", EndpointDocumentationPropertyType.NUMBER
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "note",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )

        post_doc.add_response(
            200,
            "Granted resources were updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )   
        GrantedResourceChanges.add_post_documentation(post_doc)

    @classmethod
    def handle_post(
        cls,
        path: str,
        updated_resource_values: list[dict[str, str | int | float]] | None = None,
        note: str | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=path)
        if project is None:
            return {"result": False}
        if fastapi_session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not resolve caller identity",
            )
        token_username = get_token_username(fastapi_session)
        if token_username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not resolve caller identity",
            )
        if updated_resource_values is None or len(updated_resource_values) == 0:
            return {"result": False}
        changed_resources = {}

        for new_granted_resource in updated_resource_values:
            if all(
                [
                    s in new_granted_resource
                    for s in [
                        "resource_id",
                        "compute_project_id",
                        "start",
                        "end",
                        "value",
                    ]
                ]
            ):
                found_matches = False
                for granted_resource in project.granted_resources:
                    if (
                        granted_resource.resource_id
                        == new_granted_resource["resource_id"]
                        and granted_resource.compute_project_id
                        == new_granted_resource["compute_project_id"]
                        and datetime.fromisoformat(new_granted_resource["start"])
                        == granted_resource.start
                        and datetime.fromisoformat(new_granted_resource["end"])
                        == granted_resource.end
                    ):
                        resource = db_manager.get_item(
                            Resource,
                            search_filter={"id": granted_resource.resource_id},
                        )
                        cluster = None
                        if resource is not None:
                            cluster = db_manager.get_item(
                                Cluster, search_filter={"id": resource.cluster_id}
                            )
                        if resource is not None and cluster is not None:
                            found_matches = True

                            if (
                                f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                not in changed_resources
                            ):
                                changed_resources[
                                    f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                ] = []
                            old_val = (
                                granted_resource.value / resource.display_unit_factor
                            )
                            new_val = (
                                new_granted_resource["value"]
                                / resource.display_unit_factor
                            )
                            changed_resources[
                                f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                            ].append(
                                f"{resource.name} on {cluster.name} from "
                                + f"{int(old_val) if old_val.is_integer() else old_val}"
                                + f"{"" if resource.display_unit is None else f" {resource.display_unit}"} to "
                                + f"{int(new_val) if new_val.is_integer() else new_val}"
                                + f"{"" if resource.display_unit is None else f" {resource.display_unit}"}"
                            )

                            granted_resource.value = new_granted_resource["value"]

                if not found_matches:
                    for granted_resource in project.granted_resources:
                        if (
                            granted_resource.resource_id
                            == new_granted_resource["resource_id"]
                            and granted_resource.compute_project_id
                            == new_granted_resource["compute_project_id"]
                            and datetime.fromisoformat(new_granted_resource["start"])
                            == granted_resource.start
                            and new_granted_resource["value"] == granted_resource.value
                        ):
                            resource = db_manager.get_item(
                                Resource,
                                search_filter={"id": granted_resource.resource_id},
                            )
                            cluster = None
                            if resource is not None:
                                cluster = db_manager.get_item(
                                    Cluster, search_filter={"id": resource.cluster_id}
                                )
                            if resource is not None and cluster is not None:
                                found_matches = True

                                if (
                                    f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                    not in changed_resources
                                ):
                                    changed_resources[
                                        f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                    ] = []

                                changed_resources[
                                    f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                ].append(
                                    f"Changed end: {resource.name} on {cluster.name} from "
                                    + f"{granted_resource.end.isoformat()} to {new_granted_resource["end"]}"
                                )

                                granted_resource.end = datetime.fromisoformat(
                                    new_granted_resource["end"]
                                )
                                if granted_resource.end > project.end:
                                    project.end = granted_resource.end
                if not found_matches:
                    for granted_resource in project.granted_resources:
                        if (
                            granted_resource.resource_id
                            == new_granted_resource["resource_id"]
                            and granted_resource.compute_project_id
                            == new_granted_resource["compute_project_id"]
                            and datetime.fromisoformat(new_granted_resource["end"])
                            == granted_resource.end
                            and new_granted_resource["value"] == granted_resource.value
                        ):
                            resource = db_manager.get_item(
                                Resource,
                                search_filter={"id": granted_resource.resource_id},
                            )
                            cluster = None
                            if resource is not None:
                                cluster = db_manager.get_item(
                                    Cluster, search_filter={"id": resource.cluster_id}
                                )
                            if resource is not None and cluster is not None:
                                found_matches = True

                                if (
                                    f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                    not in changed_resources
                                ):
                                    changed_resources[
                                        f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                    ] = []

                                changed_resources[
                                    f"{granted_resource.start.isoformat()} - {granted_resource.end.isoformat()}"
                                ].append(
                                    f"Changed start: {resource.name} on {cluster.name} from "
                                    + f"{granted_resource.start.isoformat()} to {new_granted_resource["start"]}"
                                )

                                granted_resource.start = datetime.fromisoformat(
                                    new_granted_resource["start"]
                                )
                                if granted_resource.start < project.start:
                                    project.start = granted_resource.start
                if not found_matches:
                    return {"result": False}

        comment = note + "\n\n" if note is not None and len(note) > 0 else ""
        comment += "\n\n".join(
            [
                f"{group}\n{"\n".join(r for r in changed_resources[group])}"
                for group in changed_resources
            ]
        )
        project.state_machine.add_event(
            Event(
                "RESOURCE_CHANGE",
                comment=comment,
                by=token_username,
            )
        )
        return {"result": db_manager.add_item(project) is not None}
