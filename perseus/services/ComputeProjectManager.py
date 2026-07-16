from typing import Any, Annotated
from datetime import datetime
from uuid import uuid4

from fastapi import Cookie, HTTPException, status

from perseus.security import CoreRoleName, get_token_username
from perseus.state_machine import Event
from perseus.datamanager import (
    DatabaseManager,
    Project,
    ResourceValueOverwrite,
    ResourceValueOverwriteType,
    LimitValueOverwriteType,
    LimitValueOverwrite,
    ComputeProject,
    ResourceValue,
    LimitValue,
)

from .BaseService import BaseService
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


class ComputeProjectManager(BaseService):

    @classmethod
    def initialize(cls):
        ComputeProjectManager.add_permission(CoreRoleName.OWNER)
        ComputeProjectManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        ComputeProjectManager.add_permission(CoreRoleName.ALLOCATION_BOARD_CHAIR)
        ComputeProjectManager.add_permission(CoreRoleName.ALLOCATION_BOARD_DELEGATE)

        get_check_doc = EndpointDocumentation(
            "check", "Check compute project manager availability"
        )
        get_check_doc.add_response(
            200,
            "Compute project manager check completed successfully",
            [],
            {},
        )
        ComputeProjectManager.add_get_documentation(get_check_doc)

        # POST /service/ComputeProjectManager/compute-project-add
        post_add_doc = EndpointDocumentation(
            "compute-project-add", "Add a compute project to a project"
        )
        post_add_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "custom_fields",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_add_doc.add_response(
            200,
            "Compute project was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_add_doc)

        # POST /service/ComputeProjectManager/compute-project-edit
        post_edit_doc = EndpointDocumentation(
            "compute-project-edit", "Edit compute project configuration and resources"
        )
        post_edit_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "custom_fields",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_changes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "resourceId", EndpointDocumentationPropertyType.STRING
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
                    "limit_changes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "limitId", EndpointDocumentationPropertyType.STRING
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
            ],
        )
        post_edit_doc.add_response(
            200,
            "Compute project was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_edit_doc)

        # POST /service/ComputeProjectManager/resource-overwrite
        post_res_ovr_doc = EndpointDocumentation(
            "resource-overwrite", "Add or edit a resource overwrite"
        )
        post_res_ovr_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_end", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "overwrite_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                    enum=[
                        "SET_PRIORITY",
                        "SET_VALUE",
                        "ADD_PARTITION",
                        "REMOVE_PARTITION",
                    ],
                ),
                EndpointDocumentationProperty(
                    "overwrite_start",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_end",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_value",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_comment",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_res_ovr_doc.add_response(
            200,
            "Resource overwrite was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_res_ovr_doc)

        # POST /service/ComputeProjectManager/resource-block
        post_res_block_doc = EndpointDocumentation(
            "resource-block", "Block a resource grant for a compute project"
        )
        post_res_block_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_end", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_res_block_doc.add_response(
            200,
            "Resource grant was blocked successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_res_block_doc)

        # POST /service/ComputeProjectManager/resource-unblock
        post_res_unblock_doc = EndpointDocumentation(
            "resource-unblock", "Unblock a resource grant for a compute project"
        )
        post_res_unblock_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_end", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_res_unblock_doc.add_response(
            200,
            "Resource grant was unblocked successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_res_unblock_doc)

        # POST /service/ComputeProjectManager/limit-overwrite
        post_limit_ovr_doc = EndpointDocumentation(
            "limit-overwrite", "Add or edit a limit overwrite"
        )
        post_limit_ovr_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_start", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "item_end", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "overwrite_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                    enum=["SET_VALUE"],
                ),
                EndpointDocumentationProperty(
                    "overwrite_start",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_end",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_value",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "overwrite_comment",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_limit_ovr_doc.add_response(
            200,
            "Limit overwrite was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        ComputeProjectManager.add_post_documentation(post_limit_ovr_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "check":
            return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_oid: str | None = None,
        item_id: str | None = None,
        item_start: str | None = None,
        item_end: str | None = None,
        compute_project_id: str | None = None,
        overwrite_id: str | None = None,
        overwrite_type: str | None = None,
        overwrite_start: str | None = None,
        overwrite_end: str | None = None,
        overwrite_value: str | int | float | None = None,
        overwrite_comment: str | None = None,
        custom_fields: dict[str, str] | None = None,
        resource_changes: list[dict[str, Any]] | None = None,
        limit_changes: list[dict[str, Any]] | None = None,
        fastapi_session: Annotated[str | None, Cookie()] = None,
        **kwargs,
    ) -> dict[str, Any]:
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

        if project_oid is None:
            return {"result": False}

        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=project_oid)
        if project is None:
            return {"result": False}

        if path == "compute-project-add":
            if any(
                [
                    cp
                    for cp in project.compute_projects
                    if cp.compute_project_id == compute_project_id
                ]
            ):
                return {"result": False}
            project.compute_projects.append(
                ComputeProject(
                    compute_project_id=compute_project_id,
                    custom_fields=custom_fields if custom_fields is not None else {},
                )
            )
            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Added new compute project\n"
                    + f"ID: {compute_project_id}\n"
                    + "\n".join(
                        [
                            f"{key}: {custom_fields[key]}"
                            for key in (
                                custom_fields if custom_fields is not None else {}
                            )
                        ]
                    ),
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}

        if path == "compute-project-edit":
            cp_index = None
            for i in range(len(project.compute_projects)):
                if project.compute_projects[i].compute_project_id == compute_project_id:
                    cp_index = i
            if cp_index is None:
                return {"result": False}
            project.compute_projects[cp_index].custom_fields = (
                custom_fields if custom_fields is not None else {}
            )

            total_resources = {}
            for granted_resource in project.granted_resources:
                phase = (
                    granted_resource.start.isoformat()
                    + "$"
                    + granted_resource.end.isoformat()
                )
                if phase not in total_resources:
                    total_resources[phase] = {}
                if granted_resource.resource_id not in total_resources[phase]:
                    total_resources[phase][granted_resource.resource_id] = 0
                total_resources[phase][
                    granted_resource.resource_id
                ] += granted_resource.value

            changes_log = []

            for resource_change in resource_changes:
                if (
                    "start" not in resource_change
                    or "end" not in resource_change
                    or "resourceId" not in resource_change
                    or "value" not in resource_change
                ):
                    return {"result": False}
                search_start = datetime.fromisoformat(resource_change["start"])
                search_end = datetime.fromisoformat(resource_change["end"])

                assigned_index = None
                unassigned_index = None
                for i in range(len(project.granted_resources)):
                    if (
                        project.granted_resources[i].resource_id
                        == resource_change["resourceId"]
                        and project.granted_resources[i].start == search_start
                        and project.granted_resources[i].end == search_end
                    ):
                        if (
                            project.granted_resources[i].compute_project_id
                            == compute_project_id
                        ):
                            if assigned_index is not None:
                                return {"result": False}
                            assigned_index = i
                        if project.granted_resources[i].compute_project_id is None:
                            if unassigned_index is not None:
                                return {"result": False}
                            unassigned_index = i

                if assigned_index is None:
                    changes_log.append(
                        f"Resource {resource_change["resourceId"]} from 0 to {resource_change["value"]}"
                    )
                else:
                    changes_log.append(
                        f"Resource {resource_change["resourceId"]} from {project.granted_resources[assigned_index].value} to {resource_change["value"]}"
                    )

                if resource_change["value"] == 0 and assigned_index is not None:
                    if unassigned_index is not None:
                        project.granted_resources[
                            unassigned_index
                        ].value += project.granted_resources[assigned_index].value
                    else:
                        project.granted_resources[assigned_index].compute_project_id = (
                            None
                        )
                elif resource_change["value"] > 0 and assigned_index is None:
                    if unassigned_index is None:
                        return {"result": False}
                    if (
                        project.granted_resources[unassigned_index].value
                        == resource_change["value"]
                    ):
                        project.granted_resources[
                            unassigned_index
                        ].compute_project_id = compute_project_id
                    elif (
                        project.granted_resources[unassigned_index].value
                        > resource_change["value"]
                    ):
                        project.granted_resources[
                            unassigned_index
                        ].value -= resource_change["value"]
                        project.granted_resources.append(
                            ResourceValue(
                                resource_id=resource_change["resourceId"],
                                value=resource_change["value"],
                                start=search_start,
                                end=search_end,
                                compute_project_id=compute_project_id,
                            )
                        )
                    else:
                        return {"result": False}
                elif resource_change["value"] > 0 and assigned_index is not None:
                    diff = (
                        resource_change["value"]
                        - project.granted_resources[assigned_index].value
                    )
                    if diff > 0:
                        if (
                            unassigned_index is None
                            or project.granted_resources[unassigned_index].value < diff
                        ):
                            return {"result": False}
                        project.granted_resources[unassigned_index].value -= diff
                        project.granted_resources[assigned_index].value += diff

                        if project.granted_resources[unassigned_index].value == 0:
                            del project.granted_resources[unassigned_index]
                    elif diff < 0:
                        project.granted_resources[assigned_index].value += diff
                        if unassigned_index is None:
                            project.granted_resources.append(
                                ResourceValue(
                                    resource_id=resource_change["resourceId"],
                                    value=abs(diff),
                                    start=search_start,
                                    end=search_end,
                                    compute_project_id=None,
                                )
                            )
                        else:
                            project.granted_resources[unassigned_index].value += abs(
                                diff
                            )

            for limit_change in limit_changes:
                if (
                    "start" not in limit_change
                    or "end" not in limit_change
                    or "limitId" not in limit_change
                    or "value" not in limit_change
                ):
                    return {"result": False}
                search_start = datetime.fromisoformat(limit_change["start"])
                search_end = datetime.fromisoformat(limit_change["end"])

                assigned_index = None
                unassigned_index = None
                for i in range(len(project.granted_limits)):
                    if (
                        project.granted_limits[i].limit_id == limit_change["limitId"]
                        and project.granted_limits[i].start == search_start
                        and project.granted_limits[i].end == search_end
                    ):
                        if (
                            project.granted_limits[i].compute_project_id
                            == compute_project_id
                        ):
                            if assigned_index is not None:
                                return {"result": False}
                            assigned_index = i
                        if project.granted_limits[i].compute_project_id is None:
                            if unassigned_index is not None:
                                return {"result": False}
                            unassigned_index = i

                if assigned_index is None:
                    changes_log.append(
                        f"Limit {limit_change["limitId"]} from 0 to {limit_change["value"]}"
                    )
                else:
                    changes_log.append(
                        f"Limit {limit_change["limitId"]} from {project.granted_limits[assigned_index].value} to {limit_change["value"]}"
                    )

                if limit_change["value"] == 0 and assigned_index is not None:
                    if unassigned_index is not None:
                        project.granted_limits[
                            unassigned_index
                        ].value += project.granted_limits[assigned_index].value
                    else:
                        project.granted_limits[assigned_index].compute_project_id = None
                elif limit_change["value"] > 0 and assigned_index is None:
                    if unassigned_index is None:
                        return {"result": False}
                    if (
                        project.granted_limits[unassigned_index].value
                        == limit_change["value"]
                    ):
                        project.granted_limits[unassigned_index].compute_project_id = (
                            compute_project_id
                        )
                    elif (
                        project.granted_limits[unassigned_index].value
                        > limit_change["value"]
                    ):
                        project.granted_limits[unassigned_index].value -= limit_change[
                            "value"
                        ]
                        project.granted_resources.append(
                            ResourceValue(
                                resource_id=limit_change["resourceId"],
                                value=limit_change["value"],
                                start=search_start,
                                end=search_end,
                                compute_project_id=compute_project_id,
                            )
                        )
                    else:
                        return {"result": False}
                elif limit_change["value"] > 0 and assigned_index is not None:
                    diff = (
                        limit_change["value"]
                        - project.granted_limits[assigned_index].value
                    )
                    if diff > 0:
                        if (
                            unassigned_index is None
                            or project.granted_limits[unassigned_index].value < diff
                        ):
                            return {"result": False}
                        project.granted_limits[unassigned_index].value -= diff
                        project.granted_limits[assigned_index].value += diff

                        if project.granted_limits[unassigned_index].value == 0:
                            del project.granted_limits[unassigned_index]
                    elif diff < 0:
                        project.granted_limits[assigned_index].value += diff
                        if unassigned_index is None:
                            project.granted_limits.append(
                                LimitValue(
                                    limit_id=limit_change["limitId"],
                                    value=abs(diff),
                                    start=search_start,
                                    end=search_end,
                                    compute_project_id=None,
                                )
                            )
                        else:
                            project.granted_limits[unassigned_index].value += abs(diff)

            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Edited compute project\n"
                    + f"ID: {compute_project_id}\n"
                    + "\n".join(
                        [
                            f"{key}: {custom_fields[key]}"
                            for key in (
                                custom_fields if custom_fields is not None else {}
                            )
                        ]
                    )
                    + ("\n" if len(changes_log) > 0 else "")
                    + "\n".join(changes_log),
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}

        if (
            item_id is None
            or item_start is None
            or item_end is None
            or compute_project_id is None
        ):
            return {"result": False}

        if path == "resource-overwrite":
            index = None
            for i in range(len(project.granted_resources)):
                if (
                    project.granted_resources[i].resource_id == item_id
                    and project.granted_resources[i].compute_project_id
                    == compute_project_id
                    and project.granted_resources[i].start.isoformat() == item_start
                    and project.granted_resources[i].end.isoformat() == item_end
                ):
                    index = i
            if index is None:
                return {"result": False}
            if overwrite_id is None:
                if (
                    overwrite_type is None
                    or overwrite_type not in ResourceValueOverwriteType
                    or overwrite_start is None
                    or overwrite_end is None
                ):
                    return {"result": False}
                new_id = str(uuid4())

                try:
                    overwrite_value = float(overwrite_value.replace(",", "."))
                except Exception:
                    overwrite_value = overwrite_value

                project.granted_resources[index].overwrites.append(
                    ResourceValueOverwrite(
                        overwrite_id=new_id,
                        type=ResourceValueOverwriteType(overwrite_type),
                        start=datetime.fromisoformat(overwrite_start),
                        end=datetime.fromisoformat(overwrite_end),
                        value=overwrite_value,
                        comment=overwrite_comment,
                    )
                )
                project.state_machine.add_event(
                    Event(
                        state_id="MANUAL_CHANGE",
                        value=None,
                        comment="Added new resource overwrite\n"
                        + f"Compute project: {compute_project_id}\n"
                        + f"Phase: {item_start} - {item_end}\n"
                        + f"Resource ID: {item_id}\n"
                        + f"Overwrite ID: {new_id}\n"
                        + f"Type: {overwrite_type}\n"
                        + f"Value: {overwrite_value}\n"
                        + f"Start: {overwrite_start}\n"
                        + f"End: {overwrite_end}\n"
                        + f"Comment: {overwrite_comment}",
                        by=token_username,
                    )
                )
                return {"result": db_manager.add_item(project) is not None}
            index2 = None
            for j in range(len(project.granted_resources[index].overwrites)):
                if (
                    project.granted_resources[index].overwrites[j].overwrite_id
                    == overwrite_id
                ):
                    index2 = j
            if index2 is None:
                return {"result": False}
            if overwrite_type is not None:
                project.granted_resources[index].overwrites[index2].type = (
                    ResourceValueOverwriteType(overwrite_type)
                )
            if overwrite_start is not None:
                project.granted_resources[index].overwrites[index2].start = (
                    datetime.fromisoformat(overwrite_start)
                )
            if overwrite_end is not None:
                project.granted_resources[index].overwrites[index2].end = (
                    datetime.fromisoformat(overwrite_end)
                )
            project.granted_resources[index].overwrites[index2].value = overwrite_value
            project.granted_resources[index].overwrites[
                index2
            ].comment = overwrite_comment
            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Edited resource overwrite\n"
                    + f"Compute project: {compute_project_id}\n"
                    + f"Phase: {item_start} - {item_end}\n"
                    + f"Resource ID: {item_id}\n"
                    + f"Overwrite ID: {overwrite_id}\n"
                    + f"Type: {overwrite_type}\n"
                    + f"Value: {overwrite_value}\n"
                    + f"Start: {overwrite_start}\n"
                    + f"End: {overwrite_end}\n"
                    + f"Comment: {overwrite_comment}",
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}
        if path == "resource-block":
            index = None
            for i in range(len(project.granted_resources)):
                if (
                    project.granted_resources[i].resource_id == item_id
                    and project.granted_resources[i].compute_project_id
                    == compute_project_id
                    and project.granted_resources[i].start.isoformat() == item_start
                    and project.granted_resources[i].end.isoformat() == item_end
                ):
                    index = i
            if index is None:
                return {"result": False}
            project.granted_resources[index].blocked = True
            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Blocked resource\n"
                    + f"Compute project: {compute_project_id}\n"
                    + f"Phase: {item_start} - {item_end}\n"
                    + f"Resource ID: {item_id}\n",
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}
        if path == "resource-unblock":
            index = None
            for i in range(len(project.granted_resources)):
                if (
                    project.granted_resources[i].resource_id == item_id
                    and project.granted_resources[i].compute_project_id
                    == compute_project_id
                    and project.granted_resources[i].start.isoformat() == item_start
                    and project.granted_resources[i].end.isoformat() == item_end
                ):
                    index = i
            if index is None:
                return {"result": False}
            project.granted_resources[index].blocked = False
            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Unblocked resource\n"
                    + f"Compute project: {compute_project_id}\n"
                    + f"Phase: {item_start} - {item_end}\n"
                    + f"Resource ID: {item_id}\n",
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}
        if path == "limit-overwrite":
            index = None
            for i in range(len(project.granted_limits)):
                if (
                    project.granted_limits[i].limit_id == item_id
                    and project.granted_limits[i].compute_project_id
                    == compute_project_id
                    and project.granted_limits[i].start.isoformat() == item_start
                    and project.granted_limits[i].end.isoformat() == item_end
                ):
                    index = i
            if index is None:
                return {"result": False}
            if overwrite_id is None:
                if (
                    overwrite_type is None
                    or overwrite_type not in LimitValueOverwriteType
                    or overwrite_start is None
                    or overwrite_end is None
                ):
                    return {"result": False}
                new_id = str(uuid4())
                project.granted_limits[index].overwrites.append(
                    LimitValueOverwrite(
                        overwrite_id=new_id,
                        type=LimitValueOverwriteType(overwrite_type),
                        start=datetime.fromisoformat(overwrite_start),
                        end=datetime.fromisoformat(overwrite_end),
                        value=overwrite_value,
                        comment=overwrite_comment,
                    )
                )
                project.state_machine.add_event(
                    Event(
                        state_id="MANUAL_CHANGE",
                        value=None,
                        comment="Added new limit overwrite\n"
                        + f"Compute project: {compute_project_id}\n"
                        + f"Phase: {item_start} - {item_end}\n"
                        + f"Limit ID: {item_id}\n"
                        + f"Overwrite ID: {new_id}\n"
                        + f"Type: {overwrite_type}\n"
                        + f"Value: {overwrite_value}\n"
                        + f"Start: {overwrite_start}\n"
                        + f"End: {overwrite_end}\n"
                        + f"Comment: {overwrite_comment}",
                        by=token_username,
                    )
                )
                return {"result": db_manager.add_item(project) is not None}
            index2 = None
            for j in range(len(project.granted_limits[index].overwrites)):
                if (
                    project.granted_limits[index].overwrites[j].overwrite_id
                    == overwrite_id
                ):
                    index2 = j
            if index2 is None:
                return {"result": False}
            if overwrite_type is not None:
                project.granted_limits[index].overwrites[index2].type = (
                    LimitValueOverwriteType(overwrite_type)
                )
            if overwrite_start is not None:
                project.granted_limits[index].overwrites[index2].start = (
                    datetime.fromisoformat(overwrite_start)
                )
            if overwrite_end is not None:
                project.granted_limits[index].overwrites[index2].end = (
                    datetime.fromisoformat(overwrite_end)
                )
            project.granted_limits[index].overwrites[index2].value = overwrite_value
            project.granted_limits[index].overwrites[index2].comment = overwrite_comment
            project.state_machine.add_event(
                Event(
                    state_id="MANUAL_CHANGE",
                    value=None,
                    comment="Edited limit overwrite\n"
                    + f"Compute project: {compute_project_id}\n"
                    + f"Phase: {item_start} - {item_end}\n"
                    + f"Limit ID: {item_id}\n"
                    + f"Overwrite ID: {overwrite_id}\n"
                    + f"Type: {overwrite_type}\n"
                    + f"Value: {overwrite_value}\n"
                    + f"Start: {overwrite_start}\n"
                    + f"End: {overwrite_end}\n"
                    + f"Comment: {overwrite_comment}",
                    by=token_username,
                )
            )
            return {"result": db_manager.add_item(project) is not None}
