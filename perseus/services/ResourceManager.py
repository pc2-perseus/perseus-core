from typing import Any

from perseus.datamanager import DatabaseManager, Cluster, Resource, Limit
from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService
from ..datamanager.Resource import ResourceType


class ResourceManager(BaseService):
    @classmethod
    def initialize(cls):
        ResourceManager.add_permission(CoreRoleName.OWNER)
        ResourceManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        ResourceManager.add_frontend_menu_item("Resource Manager", "Storage")

        get_doc = EndpointDocumentation("all", "Get all clusters, resources and limits")
        get_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "clusters",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Cluster.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Resource.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "limits",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Limit.openapi_documentation_property(),
                ),
            ],
            {
                "clusters": [
                    {
                        "_id": "6734a385088ed7cad3c387ba",
                        "id": "oculus",
                        "name": "OCuLUS",
                    },
                    {
                        "_id": "6734a385088ed7cad3c387bb",
                        "id": "noctua1",
                        "name": "Noctua 1",
                    },
                    {
                        "_id": "6734a385088ed7cad3c387bc",
                        "id": "isilon",
                        "name": "Isilon",
                    },
                    {
                        "_id": "6734a385088ed7cad3c387bd",
                        "id": "noctua2",
                        "name": "Noctua 2",
                    },
                ],
                "resources": [
                    {
                        "_id": "6734a385088ed7cad3c387c1",
                        "id": "oculus_gtx",
                        "cluster_id": "oculus",
                        "name": "oculus_gtx",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c2",
                        "id": "oculus_temp_storage",
                        "cluster_id": "oculus",
                        "name": "oculus_temp_storage",
                        "display_unit": "GB",
                        "display_unit_factor": 1000000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c4",
                        "id": "oculus_tesla",
                        "cluster_id": "oculus",
                        "name": "oculus_tesla",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c6",
                        "id": "oculus_rtx",
                        "cluster_id": "oculus",
                        "name": "oculus_rtx",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387cb",
                        "id": "oculus_cpu_h",
                        "cluster_id": "oculus",
                        "name": "oculus_cpu_h",
                        "display_unit": "million",
                        "display_unit_factor": 1000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387be",
                        "id": "noctua1_cpu_h",
                        "cluster_id": "noctua1",
                        "name": "noctua1_cpu_h",
                        "display_unit": "million",
                        "display_unit_factor": 1000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c5",
                        "id": "noctua1_temp_storage",
                        "cluster_id": "noctua1",
                        "name": "noctua1_temp_storage",
                        "display_unit": "TB",
                        "display_unit_factor": 1000000000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c7",
                        "id": "noctua1_a40",
                        "cluster_id": "noctua1",
                        "name": "noctua1_a40",
                        "display_unit": "thousand",
                        "display_unit_factor": 1000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387cc",
                        "id": "noctua1_fpga_h",
                        "cluster_id": "noctua1",
                        "name": "noctua1_fpga_h",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c9",
                        "id": "isilon_storage",
                        "cluster_id": "isilon",
                        "name": "isilon_storage",
                        "display_unit": "TB",
                        "display_unit_factor": 1000000000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387bf",
                        "id": "noctua2_cpu_h",
                        "cluster_id": "noctua2",
                        "name": "noctua2_cpu_h",
                        "display_unit": "million",
                        "display_unit_factor": 1000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c0",
                        "id": "noctua2_temp_storage",
                        "cluster_id": "noctua2",
                        "name": "noctua2_temp_storage",
                        "display_unit": "TB",
                        "display_unit_factor": 1000000000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c3",
                        "id": "noctua2_fpga_u280",
                        "cluster_id": "noctua2",
                        "name": "noctua2_fpga_u280",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387c8",
                        "id": "noctua2_a100",
                        "cluster_id": "noctua2",
                        "name": "noctua2_a100",
                        "display_unit": "thousand",
                        "display_unit_factor": 1000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c387ca",
                        "id": "noctua2_fpga_520n",
                        "cluster_id": "noctua2",
                        "name": "noctua2_fpga_520n",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                ],
                "limits": [
                    {
                        "_id": "6734a385088ed7cad3c384e5",
                        "id": "max_job_runtime",
                        "name": "Maximum job runtime",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c384e6",
                        "id": "ram_per_core",
                        "name": "RAM per core",
                        "display_unit": "GB",
                        "display_unit_factor": 1000000000,
                    },
                    {
                        "_id": "6734a385088ed7cad3c384e7",
                        "id": "cores_per_job",
                        "name": "Cores per job",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c384e8",
                        "id": "noctua1_temp_storage_files",
                        "name": "Number of storage files on Noctua1",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c384e9",
                        "id": "noctua2_temp_storage_files",
                        "name": "Number of storage files on Noctua2",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                    {
                        "_id": "6734a385088ed7cad3c384ea",
                        "id": "isilon_storage_files",
                        "name": "Number of storage files on Isilon",
                        "display_unit": None,
                        "display_unit_factor": 1,
                    },
                ],
            },
        )

        ResourceManager.add_get_documentation(get_doc)

        # POST: create/update cluster, resource, and limit
        post_cluster = EndpointDocumentation("cluster", "Create or update a cluster")
        post_cluster.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "cluster_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "item_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_cluster.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_resource = EndpointDocumentation("resource", "Create or update a resource")
        post_resource.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "cluster_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "item_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_resource.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_limit = EndpointDocumentation("limit", "Create or update a limit")
        post_limit.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "limit_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "item_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_limit.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        ResourceManager.add_post_documentation(post_cluster, description="Create a new cluster with item_id and name or update existing cluster (cluster_id) with new name")
        ResourceManager.add_post_documentation(post_resource, description="Create a new resource or update existing resource. When creating, provide item_id, cluster_id, name and resource_type; optionally display_unit and display_unit_factor. When updating, provide resource_id and cluster_id; optionally name, resource_type, display_unit, display_unit_factor.")
        ResourceManager.add_post_documentation(post_limit, description="Create a new limit with item_id and name; optionally display_unit and display_unit_factor. To update, provide limit_id and optionally name, display_unit, display_unit_factor.")

        # DELETE: remove cluster/resource/limit by id
        delete_cluster = EndpointDocumentation("cluster", "Delete a cluster")
        delete_cluster.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "cluster_id", EndpointDocumentationPropertyType.STRING
                )
            ],
        )
        delete_cluster.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        delete_resource = EndpointDocumentation("resource", "Delete a resource")
        delete_resource.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "cluster_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "resource_id", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        delete_resource.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        delete_limit = EndpointDocumentation("limit", "Delete a limit")
        delete_limit.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "limit_id", EndpointDocumentationPropertyType.STRING
                )
            ],
        )
        delete_limit.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        ResourceManager.add_delete_documentation(delete_cluster)
        ResourceManager.add_delete_documentation(delete_resource)
        ResourceManager.add_delete_documentation(delete_limit)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0914,R0915
        if path == "all":
            db_manager = DatabaseManager()
            all_clusters = db_manager.get_items(Cluster)
            if all_clusters is None:
                return {"clusters": [], "resources": [], "limits": []}
            response_clusters = []
            response_resources = []
            for cluster in all_clusters:
                cluster_dict = cluster.db_repr()
                cluster_dict["_id"] = str(cluster.db_id)
                del cluster_dict["files"]
                del cluster_dict["file_tags"]
                resources = db_manager.get_items(Resource, {"cluster_id": cluster.id})
                if resources is None:
                    return {"clusters": [], "resources": [], "limits": []}
                for resource in resources:
                    resource_dict = resource.db_repr()
                    resource_dict["_id"] = str(resource.db_id)
                    del resource_dict["files"]
                    del resource_dict["file_tags"]
                    response_resources.append(resource_dict)
                response_clusters.append(cluster_dict)
            all_limits = db_manager.get_items(Limit)
            if all_limits is None:
                return {"clusters": [], "resources": [], "limits": []}
            limits_response = []
            for limit in all_limits:
                limit_dict = limit.db_repr()
                limit_dict["_id"] = str(limit.db_id)
                del limit_dict["files"]
                del limit_dict["file_tags"]
                limits_response.append(limit_dict)
            return {
                "clusters": response_clusters,
                "resources": response_resources,
                "limits": limits_response,
            }
        return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        cluster_id: str | None = None,
        resource_id: str | None = None,
        limit_id: str | None = None,
        item_id: str | None = None,
        name: str | None = None,
        resource_type: ResourceType | None = None,
        display_unit: str | None = None,
        display_unit_factor: float | None = None,
        **kwargs
    ) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0913,R0914,R0915,R0917
        if path == "limit":
            db_manager = DatabaseManager()
            if limit_id is not None:
                all_limits = db_manager.get_items(Limit)
                if all_limits is None:
                    return {"result": False}
                limit = None
                for l in all_limits:
                    if str(l.db_id) == limit_id:
                        limit = l
                if limit is None:
                    return {"result": False}
                if name is not None:
                    limit.name = name
                limit.display_unit = display_unit
                if display_unit_factor is not None:
                    limit.display_unit_factor = display_unit_factor
                oid = db_manager.add_item(limit)
                if oid is not None:
                    return {"result": True}
            if limit_id is None and item_id is not None and name is not None:
                limit = Limit(
                    id=item_id,
                    name=name,
                    display_unit=display_unit,
                    display_unit_factor=(
                        display_unit_factor if display_unit_factor is not None else 1
                    ),
                )
                oid = db_manager.add_item(limit)
                if oid is not None:
                    return {"result": True}
        if path == "resource":
            db_manager = DatabaseManager()
            if resource_id is not None and cluster_id is not None:
                all_resources = db_manager.get_items(
                    Resource, {"cluster_id": cluster_id}
                )
                if all_resources is None:
                    return {"result": False}
                resource = None
                for r in all_resources:
                    if str(r.db_id) == resource_id:
                        resource = r
                if resource is None:
                    return {"result": False}
                if name is not None:
                    resource.name = name
                if resource_type is not None:
                    resource.resource_type = resource_type
                resource.display_unit = display_unit
                if display_unit_factor is not None:
                    resource.display_unit_factor = display_unit_factor
                oid = db_manager.add_item(resource)
                if oid is not None:
                    return {"result": True}
            if (
                resource_id is None
                and item_id is not None
                and cluster_id is not None
                and name is not None
                and resource_type is not None
            ):
                resource = Resource(
                    id=item_id,
                    cluster_id=cluster_id,
                    name=name,
                    resource_type=resource_type,
                    display_unit=display_unit,
                    display_unit_factor=(
                        display_unit_factor if display_unit_factor is not None else 1
                    ),
                )
                oid = db_manager.add_item(resource)
                if oid is not None:
                    return {"result": True}
        if path == "cluster":
            db_manager = DatabaseManager()
            if cluster_id is not None:
                all_clusters = db_manager.get_items(Cluster)
                if all_clusters is None:
                    return {"result": False}
                cluster = None
                for c in all_clusters:
                    if str(c.db_id) == cluster_id:
                        cluster = c
                if cluster is None:
                    return {"result": False}
                if name is not None:
                    cluster.name = name
                oid = db_manager.add_item(cluster)
                if oid is not None:
                    return {"result": True}
            if cluster_id is None and item_id is not None and name is not None:
                cluster = Cluster(id=item_id, name=name)
                oid = db_manager.add_item(cluster)
                if oid is not None:
                    return {"result": True}
        return {}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        return {}
