from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    Cluster,
    Resource,
    Limit,
    Node,
    NodeAvailability,
)
from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from perseus.services.BaseService import BaseService
from perseus.datamanager.Resource import ResourceType
from perseus.services.ResourceManager.NodeManager import NodeManager
from perseus.services.ResourceManager.ClusterManager import ClusterManager
from perseus.services.ResourceManager.ClusterResourceManager import (
    ClusterResourceManager,
)
from perseus.services.ResourceManager.LimitManager import LimitManager


class ResourceManager(BaseService):
    @classmethod
    def initialize(cls):
        ResourceManager.add_permission(CoreRoleName.OWNER)
        ResourceManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        ResourceManager.add_frontend_menu_item("Resource Manager", "Storage")

        # region documentation
        get_doc = EndpointDocumentation("all", "Get all clusters, resources and limits")
        get_doc.add_response(
            200,
            "Successfully retrieved all clusters, resources and limits",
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
        get_doc.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )

        ResourceManager.add_get_documentation(get_doc)

        ResourceManager.add_post_documentation(
            ClusterManager.get_post_documentation(),
            description="Create a new cluster with item_id and name or update existing cluster (cluster_id) with new name",
        )

        ResourceManager.add_post_documentation(
            ClusterResourceManager.get_post_documentation(),
            description="Create a new resource or update existing resource. When creating, provide item_id, cluster_id, name and resource_type; optionally display_unit, display_unit_factor, parent_oid, default_partitions, trackable_resources, minimum, maximum and default_value. When updating, provide resource_id and cluster_id; optionally name, resource_type, display_unit, display_unit_factor, parent_oid, default_partitions, trackable_resources, minimum, maximum and default_value.",
        )

        ResourceManager.add_post_documentation(
            LimitManager.get_post_documentation(),
            description="Create a new limit with item_id and name; optionally display_unit and display_unit_factor. To update, provide limit_id and optionally name, display_unit, display_unit_factor.",
        )

        ResourceManager.add_get_documentation(
            NodeManager.get_get_node_documentation(),
            description="Retrieve nodes with optional filtering by cluster_id and partition",
        )

        ResourceManager.add_post_documentation(
            NodeManager.get_post_node_documentation(),
            description="Create or update nodes. Add oid when you want to update an existing node. You can also provide multiple nodes in one request and mix and match create and update operations.",
        )

        ResourceManager.add_get_documentation(
            NodeManager.get_get_node_availability_documentation(),
            description="Retrieve node availabilities",
        )

        ResourceManager.add_post_documentation(
            NodeManager.get_post_node_availability_documentation(),
            description="Create or update node availabilities. Add oid when you want to update an existing availability. You can also provide multiple availabilities in one request and mix and match create and update operations.",
        )
        # endregion

    @classmethod
    def handle_get(
        cls,
        path: str,
        cluster_id: str | None = None,
        node_name: str | None = None,
        partition: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0914,R0915
        if path.startswith("node"):
            return NodeManager.handle_get(
                path=path,
                cluster_id=cluster_id,
                node_name=node_name,
                partition=partition,
                **kwargs,
            )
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

        raise HTTPException(status_code=400, detail="Invalid request")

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
        parent_oid: str | None = None,
        default_partitions: list[str] | None = None,
        trackable_resources: list[str] | None = None,
        minimum: int | None = None,
        maximum: int | None = None,
        default_value: int | None = None,
        nodes: list[dict[str, Any]] | None = None,
        node_availabilities: list[dict[str, Any]] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0913,R0914,R0915,R0917
        if path == "limit":
            return LimitManager.handle_post(
                path=path,
                limit_id=limit_id,
                item_id=item_id,
                name=name,
                display_unit=display_unit,
                display_unit_factor=display_unit_factor,
            )
        if path == "resource":
            return ClusterResourceManager.handle_post(
                path=path,
                cluster_id=cluster_id,
                resource_id=resource_id,
                item_id=item_id,
                name=name,
                resource_type=resource_type,
                display_unit=display_unit,
                display_unit_factor=display_unit_factor,
                parent_oid=parent_oid,
                default_partitions=default_partitions,
                trackable_resources=trackable_resources,
                minimum=minimum,
                maximum=maximum,
                default_value=default_value,
                **kwargs,
            )
        if path == "cluster":
            return ClusterManager.handle_post(
                path=path, cluster_id=cluster_id, item_id=item_id, name=name, **kwargs
            )
        if path.startswith("node"):
            return NodeManager.handle_post(
                path=path,
                nodes=nodes,
                node_availabilities=node_availabilities,
                **kwargs,
            )
        raise HTTPException(status_code=400, detail="Invalid request")

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        return {}
