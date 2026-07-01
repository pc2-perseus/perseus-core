from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import (
    DatabaseManager,
    Node,
    NodeAvailability,
    Cluster,
    NodeResource,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.services import BaseService
from perseus.logger import development_logger


class NodeManager(BaseService):

    @classmethod
    def initialize(cls):
        pass

    # region documentation
    @classmethod
    def get_post_node_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "node",
            "Create or update nodes.",
        )

        node_payload = Node.openapi_documentation_property(include_id=False)
        node_payload = cls._add_oid_property_to_payload(node_payload)

        documentation.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "nodes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=node_payload,
                )
            ],
        )
        documentation.add_response(
            200,
            "Nodes were created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )
        documentation.add_response(
            404,
            "Node or cluster not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Cluster with oid 6734a385088ed7cad3c387ba not found"},
        )

        return documentation

    @classmethod
    def get_get_node_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "node", "Fetch nodes or inspect a single node with availability history"
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                name="cluster_id",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description=(
                    "Filter nodes by cluster identifier. Required together with "
                    "`node_name` when fetching a specific node."
                ),
            )
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                name="node_name",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description=(
                    "Identifier of the node within the cluster. "
                    "Provide together with `cluster_id` to fetch a specific node "
                    "and its availability history."
                ),
            )
        )

        node_list_property = EndpointDocumentationProperty(
            "nodes",
            EndpointDocumentationPropertyType.ARRAY,
            EndpointDocumentationPropertyType.NULL,
            items=Node.openapi_documentation_property(),
        )

        node_property = Node.openapi_documentation_property()
        node_property.types = node_property.types + (
            EndpointDocumentationPropertyType.NULL,
        )

        availability_history_property = EndpointDocumentationProperty(
            "availability_history",
            EndpointDocumentationPropertyType.ARRAY,
            EndpointDocumentationPropertyType.NULL,
            items=NodeAvailability.openapi_documentation_property(),
        )

        documentation.add_response(
            200,
            "Nodes were fetched successfully",
            [
                node_list_property,
                node_property,
                availability_history_property,
            ],
            example={
                "node": {
                    "_id": "6734a385088ed7cad3c387f0",
                    "node_name": "oculus001",
                    "cluster_oid": "6734a385088ed7cad3c387ba",
                    "partitions": ["default", "gpu"],
                    "start": "2024-01-10T08:00:00",
                    "end": None,
                    "available_resources": [
                        {
                            "_id": "6734a385088ed7cad3c387f1",
                            "resource_id": "oculus_cpu_h",
                            "value": 128,
                            "seconds_required": 0,
                        },
                        {
                            "_id": "6734a385088ed7cad3c387f2",
                            "resource_id": "oculus_gpu_rtx",
                            "value": 4,
                            "seconds_required": 0,
                        },
                    ],
                },
                "availability_history": [
                    {
                        "_id": "6734a385088ed7cad3c38801",
                        "node_oid": "6734a385088ed7cad3c387f0",
                        "cluster_oid": "6734a385088ed7cad3c387ba",
                        "start": "2024-01-10T08:00:00",
                        "end": "2024-01-11T08:00:00",
                        "state": "AVAILABLE",
                        "responsibility": None,
                    },
                    {
                        "_id": "6734a385088ed7cad3c38803",
                        "node_oid": "6734a385088ed7cad3c387f0",
                        "cluster_oid": "6734a385088ed7cad3c387ba",
                        "start": "2024-01-15T00:00:00",
                        "end": None,
                        "state": "MAINTENANCE",
                        "responsibility": "Operations",
                    },
                ],
            },
        )
        documentation.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )
        documentation.add_response(
            404,
            "Cluster or node not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Node not found"},
        )

        return documentation

    @classmethod
    def get_post_node_availability_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "node/update-availability",
            "Create or update node availability entries",
        )

        availability_payload = NodeAvailability.openapi_documentation_property(
            include_id=False
        )
        availability_payload = cls._add_oid_property_to_payload(availability_payload)

        documentation.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "node_availabilities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=availability_payload,
                )
            ],
        )
        documentation.add_response(
            200,
            "Availability entries were created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                ),
                EndpointDocumentationProperty(
                    "force_closed",
                    EndpointDocumentationPropertyType.BOOLEAN,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
            {"result": True, "force_closed": True},
        )
        documentation.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )
        documentation.add_response(
            404,
            "Node or node availability entry not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "NodeAvailability with oid 6734a385088ed7cad3c38810 not found"},
        )

        return documentation

    @classmethod
    def get_get_node_availability_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "node/current", "Fetch current availability per node"
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                name="cluster_id",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description=(
                    "Limit the lookup to a specific cluster. "
                    "When omitted, availability for all clusters is returned."
                ),
            )
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                name="partition",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description=(
                    "Filter by partition within the given cluster. "
                    "Requires `cluster_id`."
                ),
            )
        )
        documentation.add_response(
            200,
            "Current availability information was fetched successfully",
            [
                EndpointDocumentationProperty(
                    "node_availabilities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=NodeAvailability.openapi_documentation_property(),
                )
            ],
            example={
                "node_availabilities": [
                    {
                        "_id": "6734a385088ed7cad3c38810",
                        "node_oid": "6734a385088ed7cad3c387f0",
                        "cluster_oid": "6734a385088ed7cad3c387ba",
                        "start": "2024-01-15T00:00:00",
                        "end": None,
                        "state": "MAINTENANCE",
                        "responsibility": "Operations",
                    },
                    {
                        "_id": "6734a385088ed7cad3c38811",
                        "node_oid": "6734a385088ed7cad3c387f5",
                        "cluster_oid": "6734a385088ed7cad3c387ba",
                        "start": "2024-01-20T12:00:00",
                        "end": None,
                        "state": "AVAILABLE",
                        "responsibility": None,
                    },
                ]
            },
        )
        documentation.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )
        documentation.add_response(
            404,
            "Cluster not found",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Cluster not found"},
        )

        return documentation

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
        db_manager = DatabaseManager()

        # region GET /node
        if path == "node":
            # /ResourceManager/node?node_name=node_name&cluster_id=cluster_id
            if node_name is not None and cluster_id is not None:
                return cls._handle_get_single_node(db_manager, cluster_id, node_name)

            # /ResourceManager/node?cluster_id=cluster_id
            if cluster_id is not None:
                cluster = cls._get_cluster_or_404(db_manager, cluster_id)
                nodes = db_manager.get_items(
                    Node, search_filter={"cluster_oid": str(cluster.db_id)}
                )
                return {"nodes": [node.json_repr() for node in (nodes or [])]}

            # /ResourceManager/node
            nodes = db_manager.get_items(Node)
            return {"nodes": [node.json_repr() for node in (nodes or [])]}
        # endregion

        # region GET /node/current
        if path == "node/current":
            search_filter = cls._build_current_filter()

            # Add cluster-specific filters if provided
            if cluster_id is not None:
                cluster = cls._get_cluster_or_404(db_manager, cluster_id)
                search_filter["cluster_oid"] = str(cluster.db_id)

                # Add partition filter if provided
                if partition is not None:
                    search_filter["partitions"] = partition

            nodes = db_manager.get_items(Node, search_filter=search_filter)
            availability = cls._get_current_node_availabilities(db_manager, nodes or [])
            return {"node_availabilities": availability}
        # endregion

        raise HTTPException(status_code=400, detail="Invalid request")

    @classmethod
    def handle_post(
        cls,
        path: str,
        nodes: list[dict[str, Any]] | None = None,
        node_availabilities: list[dict[str, Any]] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()

        # region POST /node
        if path == "node":
            if nodes is not None:
                start_time = datetime.now(tz=timezone.utc)
                for node_data in nodes:
                    # Update existing node or create new one
                    if "oid" in node_data:
                        node = cls._get_node_or_404(db_manager, node_data["oid"])
                        cls._update_node_from_data(node, node_data)
                    else:
                        node = Node.load(**node_data)

                    # Validate cluster exists
                    cls._validate_cluster_exists(db_manager, node.cluster_oid)

                    db_manager.add_item(node)

                duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
                development_logger.info(
                    f"Processed {len(nodes)} nodes in {duration} seconds."
                )
                return {"result": True}
        # endregion

        # region POST /node/update-availability
        if path == "node/update-availability":
            if node_availabilities is not None:
                start_time = datetime.now(tz=timezone.utc)
                force_closed_item = False

                for node_availability_data in node_availabilities:
                    # Update existing availability or create new one
                    if "oid" in node_availability_data:
                        node_availability = db_manager.get_item(
                            NodeAvailability, oid=node_availability_data["oid"]
                        )
                        if node_availability is None:
                            raise HTTPException(
                                status_code=404,
                                detail=f"NodeAvailability with oid {node_availability_data['oid']} not found",
                            )
                        cls._update_node_availability_from_data(
                            node_availability, node_availability_data
                        )
                    else:
                        # Check if there is a running entry for the node
                        current_filter = {
                            "node_oid": node_availability_data["node_oid"],
                            **cls._build_current_filter(),
                        }
                        existing_availability = db_manager.get_item(
                            NodeAvailability, search_filter=current_filter
                        )

                        if existing_availability is not None:
                            # Close existing entry
                            existing_availability.end = datetime.now(tz=timezone.utc)
                            db_manager.add_item(existing_availability)
                            force_closed_item = True

                        # If start date is not provided, set it to now
                        if "start" not in node_availability_data:
                            node_availability_data["start"] = datetime.now(
                                tz=timezone.utc
                            ).isoformat()

                        node_availability = NodeAvailability.load(
                            **node_availability_data
                        )

                    # Validate node exists
                    cls._get_node_or_404(db_manager, node_availability.node_oid)

                    db_manager.add_item(node_availability)

                duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
                development_logger.info(
                    f"Processed {len(node_availabilities)} node_availabilities in {duration} seconds."
                )

                if force_closed_item:
                    development_logger.info(
                        "One or more existing availability entries were force-closed."
                    )
                    return {"result": True, "force_closed": True}

                return {"result": True}
        # endregion

        raise HTTPException(status_code=400, detail="Invalid request")

    # region helper methods
    @classmethod
    def _handle_get_single_node(
        cls, db_manager: DatabaseManager, cluster_id: str, node_name: str
    ) -> dict[str, Any]:
        """Handle GET request for a single node with availability history."""
        cluster = cls._get_cluster_or_404(db_manager, cluster_id)

        node = db_manager.get_item(
            Node,
            search_filter={
                "node_name": node_name,
                "cluster_oid": str(cluster.db_id),
            },
        )
        if node is None:
            raise HTTPException(status_code=404, detail="Node not found")

        node_availability = db_manager.get_items(
            NodeAvailability,
            search_filter={
                "node_oid": str(node.db_id),
                "cluster_oid": str(cluster.db_id),
            },
        )
        return {
            "node": node.json_repr(),
            "availability_history": [
                avail.json_repr() for avail in (node_availability or [])
            ],
        }

    @classmethod
    def _update_node_from_data(cls, node: Node, node_data: dict[str, Any]) -> None:
        """Update a Node object with data from a dictionary."""
        node.node_name = node_data["node_name"]
        node.cluster_oid = node_data["cluster_oid"]
        node.partitions = node_data["partitions"]
        node.start = datetime.fromisoformat(node_data["start"])
        node.end = cls._parse_datetime_field(node_data, "end")

        # Clear existing resources and add new ones
        node.available_resources = []
        for res_data in node_data.get("available_resources", []):
            res = NodeResource(
                resource_id=res_data["resource_id"],
                value=res_data["value"],
                seconds_required=res_data["seconds_required"],
            )
            node.available_resources.append(res)

    @classmethod
    def _update_node_availability_from_data(
        cls, availability: NodeAvailability, data: dict[str, Any]
    ) -> None:
        """Update a NodeAvailability object with data from a dictionary."""
        availability.node_oid = data["node_oid"]
        availability.start = datetime.fromisoformat(data["start"])
        availability.end = cls._parse_datetime_field(data, "end")
        availability.state = data["state"]
        availability.responsibility = data.get("responsibility")

    @staticmethod
    def _parse_datetime_field(data: dict[str, Any], field: str) -> datetime | None:
        """Parse a datetime field from data dict, returning None if not present or null."""
        if field in data and data[field] is not None:
            return datetime.fromisoformat(data[field])
        return None

    @staticmethod
    def _add_oid_property_to_payload(
        payload: EndpointDocumentationProperty,
    ) -> EndpointDocumentationProperty:
        """Add 'oid' property to the beginning of a documentation payload."""
        if payload.properties is None:
            payload.properties = []
        payload.properties.insert(
            0,
            EndpointDocumentationProperty(
                "oid",
                EndpointDocumentationPropertyType.STRING,
                EndpointDocumentationPropertyType.NULL,
            ),
        )
        return payload

    @staticmethod
    def _get_cluster_or_404(db_manager: DatabaseManager, cluster_id: str) -> Cluster:
        """Fetch a cluster by ID or raise 404 error."""
        cluster = db_manager.get_item(Cluster, search_filter={"id": cluster_id})
        if cluster is None:
            raise HTTPException(status_code=404, detail="Cluster not found")
        return cluster

    @staticmethod
    def _get_node_or_404(db_manager: DatabaseManager, oid: str) -> Node:
        """Fetch a node by OID or raise 404 error."""
        node = db_manager.get_item(Node, oid=oid)
        if node is None:
            raise HTTPException(
                status_code=404, detail=f"Node with oid {oid} not found"
            )
        return node

    @staticmethod
    def _validate_cluster_exists(db_manager: DatabaseManager, cluster_oid: str) -> None:
        """Validate that a cluster exists or raise 404 error."""
        cluster = db_manager.get_item(Cluster, oid=cluster_oid)
        if cluster is None:
            raise HTTPException(
                status_code=404, detail=f"Cluster with oid {cluster_oid} not found"
            )

    @staticmethod
    def _build_current_filter() -> dict[str, Any]:
        """Build a filter to find currently active entries based on start and end times."""
        return {
            "$or": [
                {"end": {"$exists": False}},
                {"end": None},
                {
                    "$expr": {
                        "$and": [
                            {
                                "$lte": [
                                    {"$dateFromString": {"dateString": "$start"}},
                                    "$$NOW",
                                ]
                            },
                            {
                                "$gt": [
                                    {"$dateFromString": {"dateString": "$end"}},
                                    "$$NOW",
                                ]
                            },
                        ]
                    }
                },
            ],
        }

    @staticmethod
    def _get_current_node_availabilities(
        db_manager: DatabaseManager, nodes: list[Node]
    ) -> list[dict[str, Any]]:
        """Fetch current node availabilities for a list of nodes."""
        availability = []
        current_filter = NodeManager._build_current_filter()

        for node in nodes:
            node_availability = db_manager.get_item(
                NodeAvailability,
                search_filter={"node_oid": str(node.db_id), **current_filter},
            )
            if node_availability is not None:
                availability.append(node_availability.json_repr())
            else:
                # If no current availability entry exists, the node is considered AVAILABLE
                na = NodeAvailability(
                    node_oid=str(node.db_id),
                    start=node.start,
                    end=None,
                    state="AVAILABLE",
                    responsibility=None,
                ).json_repr()
                na["_id"] = None  # Indicate this is a synthetic entry
                availability.append(na)

        return availability

    # endregion
