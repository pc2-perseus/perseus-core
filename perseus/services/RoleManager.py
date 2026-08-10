from typing import Any

from perseus.datamanager import DatabaseManager, Role
from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class RoleManager(BaseService):
    @classmethod
    def initialize(cls):
        RoleManager.add_permission(CoreRoleName.OWNER)
        RoleManager.add_permission(CoreRoleName.SECURITY_MANAGER)
        RoleManager.add_frontend_menu_item("Role Manager", "Groups")

        get_doc = EndpointDocumentation("all", "Get all roles")
        get_doc.add_response(
            200,
            "Roles were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "roles",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "name",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "groups",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items", EndpointDocumentationPropertyType.STRING
                                ),
                            ),
                            EndpointDocumentationProperty(
                                "users",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items", EndpointDocumentationPropertyType.STRING
                                ),
                            ),
                            EndpointDocumentationProperty(
                                "permissions",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "method",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "endpoint",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            {
                "roles": [
                    {
                        "name": "OWNER",
                        "groups": [],
                        "users": [
                            "admin_username",
                        ],
                        "permissions": [
                            {"method": "POST", "endpoint": "/service/CreateProject/*"},
                            {"method": "GET", "endpoint": "/service/DataExport/*"},
                            {"method": "DELETE", "endpoint": "/tasks/DataFix/assign"},
                            {
                                "method": "POST",
                                "endpoint": "/service/DataDeletionManager/*",
                            },
                            {"method": "POST", "endpoint": "/service/Publications/*"},
                            {"method": "GET", "endpoint": "/tasks/DataFix"},
                            {"method": "POST", "endpoint": "/action/TechnicalReview/*"},
                            {"method": "POST", "endpoint": "/action/RABDecision/*"},
                            {
                                "method": "POST",
                                "endpoint": "/service/AffiliationManager/*",
                            },
                            {
                                "method": "GET",
                                "endpoint": "/tasks/ComputeProjectGranting",
                            },
                            {"method": "POST", "endpoint": "/service/CreatePerson/*"},
                            {"method": "GET", "endpoint": "/service/ProjectSearch/*"},
                            {
                                "method": "GET",
                                "endpoint": "/tasks/ComputeProjectRunning/*",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/RABDecision/assign",
                            },
                            {
                                "method": "POST",
                                "endpoint": "/tasks/ComputeProjectGranting/assign",
                            },
                            {"method": "POST", "endpoint": "/tasks/NHRDecision/assign"},
                            {"method": "POST", "endpoint": "/service/SessionManager/*"},
                            {
                                "method": "GET",
                                "endpoint": "/service/AffiliationManager/*",
                            },
                            {"method": "DELETE", "endpoint": "/service/PersonSearch/*"},
                            {
                                "method": "POST",
                                "endpoint": "/action/ComputeProjectGranting/*",
                            },
                            {"method": "GET", "endpoint": "/tasks/PendingReport/*"},
                            {"method": "POST", "endpoint": "/service/ProductionLogs/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/ComputeProjectGranting/assign",
                            },
                            {"method": "POST", "endpoint": "/service/ProjectSearch/*"},
                            {"method": "GET", "endpoint": "/tasks/ScientificReview"},
                            {"method": "POST", "endpoint": "/service/PersonEdit/*"},
                            {"method": "POST", "endpoint": "/action/Archive/*"},
                            {"method": "GET", "endpoint": "/tasks/NHRDecision/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/AffiliationManager/*",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/service/ClusterConfig/*",
                            },
                            {"method": "GET", "endpoint": "/service/CreateProject/*"},
                            {"method": "DELETE", "endpoint": "/service/DataExport/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/DevelopmentLogs/*",
                            },
                            {"method": "GET", "endpoint": "/file/*"},
                            {
                                "method": "POST",
                                "endpoint": "/service/NotificationManager/*",
                            },
                            {"method": "GET", "endpoint": "/service/PersonSearch/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/ProductionLogs/*",
                            },
                            {"method": "POST", "endpoint": "/service/ProjectEdit/*"},
                            {"method": "POST", "endpoint": "/file/project/*"},
                            {
                                "method": "POST",
                                "endpoint": "/service/ResourceManager/*",
                            },
                            {"method": "POST", "endpoint": "/service/RoleManager/*"},
                            {"method": "GET", "endpoint": "/service/Settings/*"},
                            {"method": "DELETE", "endpoint": "/service/Settings/*"},
                            {"method": "GET", "endpoint": "/tasks/Archive/*"},
                            {
                                "method": "GET",
                                "endpoint": "/tasks/ComputeProjectGranting/*",
                            },
                            {
                                "method": "GET",
                                "endpoint": "/tasks/ComputeProjectRunning",
                            },
                            {"method": "POST", "endpoint": "/tasks/DataFix/assign"},
                            {"method": "GET", "endpoint": "/tasks/ExportControl"},
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/ExportControl/assign",
                            },
                            {"method": "GET", "endpoint": "/tasks/FormalReview"},
                            {"method": "POST", "endpoint": "/action/NHRDecision/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/NHRDecision/assign",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/PendingReport/assign",
                            },
                            {"method": "GET", "endpoint": "/tasks/RABDecision/*"},
                            {
                                "method": "POST",
                                "endpoint": "/action/ScientificReview/*",
                            },
                            {"method": "GET", "endpoint": "/tasks/TechnicalReview"},
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/TechnicalReview/assign",
                            },
                            {"method": "GET", "endpoint": "/service/ClusterConfig/*"},
                            {"method": "POST", "endpoint": "/service/ClusterConfig/*"},
                            {"method": "GET", "endpoint": "/service/CreatePerson/*"},
                            {"method": "DELETE", "endpoint": "/service/CreatePerson/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/CreateProject/*",
                            },
                            {
                                "method": "GET",
                                "endpoint": "/service/DataDeletionManager/*",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/service/DataDeletionManager/*",
                            },
                            {"method": "POST", "endpoint": "/service/DataExport/*"},
                            {"method": "GET", "endpoint": "/service/DevelopmentLogs/*"},
                            {
                                "method": "POST",
                                "endpoint": "/service/DevelopmentLogs/*",
                            },
                            {"method": "GET", "endpoint": "/service/GDPR/*"},
                            {"method": "POST", "endpoint": "/service/GDPR/*"},
                            {"method": "DELETE", "endpoint": "/service/GDPR/*"},
                            {
                                "method": "GET",
                                "endpoint": "/service/NotificationManager/*",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/service/NotificationManager/*",
                            },
                            {"method": "GET", "endpoint": "/service/PersonEdit/*"},
                            {"method": "DELETE", "endpoint": "/service/PersonEdit/*"},
                            {"method": "POST", "endpoint": "/service/PersonSearch/*"},
                            {"method": "GET", "endpoint": "/service/ProductionLogs/*"},
                            {"method": "GET", "endpoint": "/service/ProjectEdit/*"},
                            {"method": "DELETE", "endpoint": "/service/ProjectEdit/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/ProjectSearch/*",
                            },
                            {"method": "GET", "endpoint": "/service/Publications/*"},
                            {"method": "DELETE", "endpoint": "/service/Publications/*"},
                            {"method": "GET", "endpoint": "/service/ResourceManager/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/ResourceManager/*",
                            },
                            {"method": "GET", "endpoint": "/service/RoleManager/*"},
                            {"method": "DELETE", "endpoint": "/service/RoleManager/*"},
                            {"method": "GET", "endpoint": "/service/SessionManager/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/SessionManager/*",
                            },
                            {"method": "POST", "endpoint": "/service/Settings/*"},
                            {"method": "GET", "endpoint": "/tasks/Archive"},
                            {"method": "POST", "endpoint": "/tasks/Archive/assign"},
                            {"method": "DELETE", "endpoint": "/tasks/Archive/assign"},
                            {
                                "method": "POST",
                                "endpoint": "/action/ComputeProjectRunning/*",
                            },
                            {
                                "method": "POST",
                                "endpoint": "/tasks/ComputeProjectRunning/assign",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/ComputeProjectRunning/assign",
                            },
                            {"method": "POST", "endpoint": "/action/DataFix/*"},
                            {"method": "GET", "endpoint": "/tasks/DataFix/*"},
                            {"method": "POST", "endpoint": "/action/ExportControl/*"},
                            {"method": "GET", "endpoint": "/tasks/ExportControl/*"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/ExportControl/assign",
                            },
                            {"method": "POST", "endpoint": "/action/FormalReview/*"},
                            {"method": "GET", "endpoint": "/tasks/FormalReview/*"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/FormalReview/assign",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/FormalReview/assign",
                            },
                            {"method": "GET", "endpoint": "/tasks/NHRDecision"},
                            {"method": "POST", "endpoint": "/action/PendingReport/*"},
                            {"method": "GET", "endpoint": "/tasks/PendingReport"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/PendingReport/assign",
                            },
                            {"method": "GET", "endpoint": "/tasks/RABDecision"},
                            {"method": "POST", "endpoint": "/tasks/RABDecision/assign"},
                            {"method": "GET", "endpoint": "/tasks/ScientificReview/*"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/ScientificReview/assign",
                            },
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/ScientificReview/assign",
                            },
                            {"method": "GET", "endpoint": "/tasks/TechnicalReview/*"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/TechnicalReview/assign",
                            },
                        ],
                    },
                    {
                        "name": "FORMAL_REVIEWER",
                        "groups": ["ldap-group-123"],
                        "users": [],
                        "permissions": [
                            {"method": "GET", "endpoint": "/service/Settings/*"},
                            {"method": "POST", "endpoint": "/service/Settings/*"},
                            {"method": "POST", "endpoint": "/service/ProjectSearch/*"},
                            {"method": "DELETE", "endpoint": "/service/Settings/*"},
                            {"method": "POST", "endpoint": "/service/PersonSearch/*"},
                            {"method": "GET", "endpoint": "/service/ProjectSearch/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/service/ProjectSearch/*",
                            },
                            {"method": "DELETE", "endpoint": "/service/Publications/*"},
                            {
                                "method": "POST",
                                "endpoint": "/tasks/FormalReview/assign",
                            },
                            {"method": "GET", "endpoint": "/service/PersonSearch/*"},
                            {"method": "DELETE", "endpoint": "/service/PersonSearch/*"},
                            {"method": "GET", "endpoint": "/file/*"},
                            {"method": "POST", "endpoint": "/file/project/*"},
                            {"method": "GET", "endpoint": "/service/Publications/*"},
                            {"method": "POST", "endpoint": "/service/Publications/*"},
                            {"method": "POST", "endpoint": "/action/FormalReview/*"},
                            {"method": "GET", "endpoint": "/tasks/FormalReview"},
                            {"method": "GET", "endpoint": "/tasks/FormalReview/*"},
                            {
                                "method": "DELETE",
                                "endpoint": "/tasks/FormalReview/assign",
                            },
                        ],
                    },
                ],
            },
        )

        post_doc = EndpointDocumentation("update", "Update a role")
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
                    "users",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "groups",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "permissions",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "method",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                            EndpointDocumentationProperty(
                                "endpoint",
                                EndpointDocumentationPropertyType.STRING,
                            ),
                        ],
                    ),
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Role was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        delete_doc = EndpointDocumentation("{role_name}", "Delete a role")
        delete_doc.add_response(
            200,
            "Role deletion was processed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": False},
        )

        RoleManager.add_get_documentation(get_doc)
        RoleManager.add_post_documentation(
            post_doc,
            description="Update an existing role identified by the request body name field.",
        )
        RoleManager.add_delete_documentation(
            delete_doc,
            description="Delete a role. Currently a no-op: always returns result=false.",
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        all_roles = db_manager.get_items(Role)
        if all_roles is None:
            return {"roles": []}
        return_roles = []
        for role in all_roles:
            return_roles.append(
                {
                    "name": role.name,
                    "groups": role.groups,
                    "users": role.users,
                    "permissions": [
                        {"method": permission[0], "endpoint": permission[1]}
                        for permission in role.permissions
                    ],
                }
            )
        return {"roles": return_roles}

    @classmethod
    def handle_post(
        cls,
        path: str,
        name: str | None = None,
        groups: list[str] | None = None,
        users: list[str] | None = None,
        permissions: list[dict[str, str]] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0913,R0917
        if path == "update":
            db_manager = DatabaseManager()
            patched_role = db_manager.get_item(Role, search_filter={"name": name})
            if patched_role is None:
                return {"result": False}

            if patched_role.name == CoreRoleName.OWNER.value and len(users) == 0:
                return {"result": False}

            patched_role.groups = groups
            patched_role.users = users
            old_permissions = patched_role.permissions
            for permission in old_permissions:
                patched_role.remove_permission(permission[0], permission[1])
            try:
                for permission in permissions:
                    patched_role.add_permission(
                        permission["method"], permission["endpoint"]
                    )
            except KeyError:
                return {"result": False}
            given_id = db_manager.add_item(patched_role)
            return {"result": given_id is not None}
        return {"result": False}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        """db_manager = DatabaseManager()
        fetched_role = db_manager.fetch_role_by_name(path)
        if fetched_role is None:
            return {"result": False}

        if fetched_role.name == CoreRoleName.OWNER.value:
            return {"result": False}

        deletion_result = db_manager.delete_role(fetched_role)
        return {"result": True if deletion_result else False}"""
        return {"result": False}
