from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Cluster
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.services import BaseService


class ClusterManager(BaseService):
    @classmethod
    def initialize(cls):
        pass

    @classmethod
    def get_post_documentation(cls) -> EndpointDocumentation:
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
                EndpointDocumentationProperty(
                    "is_active",
                    EndpointDocumentationPropertyType.BOOLEAN,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_cluster.add_response(
            200,
            "Cluster was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_cluster.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )

        return post_cluster

    @classmethod
    def handle_post(
        cls,
        path: str,
        cluster_id: str | None = None,
        item_id: str | None = None,
        name: str | None = None,
        is_active: bool | None = None,
        **kwargs,
    ) -> dict[str, Any]:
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
            if is_active is not None:
                cluster.is_active = is_active
            oid = db_manager.add_item(cluster)
            if oid is not None:
                return {"result": True}
        if cluster_id is None and item_id is not None and name is not None:
            cluster = Cluster(id=item_id, name=name)
            if is_active is not None:
                cluster.is_active = is_active
            oid = db_manager.add_item(cluster)
            if oid is not None:
                return {"result": True}

        raise HTTPException(status_code=400, detail="Invalid request")
