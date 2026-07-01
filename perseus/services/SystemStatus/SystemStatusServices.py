from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, SystemStatusService, Cluster, Resource
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.services import BaseService


VALID_DOMAINS = ["cluster", "central_services"]


class SystemStatusServices(BaseService):
    @classmethod
    def initialize(cls):
        return

    @classmethod
    def get_get_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "services", "Fetch active system status services"
        )
        documentation.add_response(
            200,
            "Services were fetched successfully",
            [
                EndpointDocumentationProperty(
                    "services",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=SystemStatusService.openapi_documentation_property(),
                )
            ],
            {
                "services": [
                    {
                        "_id": "6734a385088ed7cad3c387ba",
                        "files": {},
                        "file_tags": {},
                        "name": "Noctua 2 Login Nodes",
                        "domain": "cluster",
                        "cluster_id": "noctua2",
                        "linked_resource_id": "noctua2_cpu_h",
                        "display_rank": 10,
                        "is_active": True,
                    }
                ]
            },
        )
        return documentation

    @classmethod
    def get_post_new_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "services/new", "Create a system status service"
        )
        documentation.request_body = cls._service_request_body()
        documentation.add_response(
            200,
            "Service was created successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(400, "Required fields are missing or invalid")
        documentation.add_response(404, "Referenced cluster or resource was not found")
        return documentation

    @classmethod
    def get_post_update_documentation(cls) -> EndpointDocumentation:
        documentation = EndpointDocumentation(
            "services/{service_oid}", "Update a system status service"
        )
        documentation.add_parameter(
            EndpointDocumentationParameter(
                "service_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the system status service to update",
                required=True,
            )
        )
        documentation.request_body = cls._service_request_body()
        documentation.add_response(
            200,
            "Service was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        documentation.add_response(400, "Required fields are missing or invalid")
        documentation.add_response(
            404, "Service or referenced cluster/resource was not found"
        )
        return documentation

    @classmethod
    def _service_request_body(cls) -> EndpointDocumentationProperty:
        return EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "domain",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                    enum=["cluster", "central_services"],
                ),
                EndpointDocumentationProperty(
                    "cluster_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "linked_resource_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_rank",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "is_active",
                    EndpointDocumentationPropertyType.BOOLEAN,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )

    @classmethod
    def _save_result(cls, result) -> dict[str, bool]:
        return {"result": result is not None}

    @classmethod
    def _get_service_or_404(
        cls, db_manager: DatabaseManager, service_oid: str
    ) -> SystemStatusService:
        service = db_manager.get_item(SystemStatusService, oid=service_oid)
        if service is None:
            raise HTTPException(status_code=404, detail="Service not found")
        return service

    @classmethod
    def _validate_domain(cls, domain: str | None) -> None:
        if domain is not None and domain not in VALID_DOMAINS:
            raise HTTPException(status_code=400, detail="Invalid domain")

    @classmethod
    def _validate_references(
        cls,
        db_manager: DatabaseManager,
        domain: str | None,
        cluster_id: str | None,
        linked_resource_id: str | None,
    ) -> None:
        cls._validate_domain(domain)

        if domain == "cluster" and cluster_id is None:
            raise HTTPException(status_code=400, detail="Missing required fields")

        if domain == "cluster":
            cluster = db_manager.get_item(Cluster, search_filter={"id": cluster_id})
            if cluster is None:
                raise HTTPException(status_code=404, detail="Cluster not found")

        if linked_resource_id is not None:
            resource = db_manager.get_item(
                Resource, search_filter={"id": linked_resource_id}
            )
            if resource is None:
                raise HTTPException(status_code=404, detail="Resource not found")
            if domain == "cluster" and resource.cluster_id != cluster_id:
                raise HTTPException(
                    status_code=400,
                    detail="Linked resource does not belong to the selected cluster",
                )

    @classmethod
    def _normalize_references(
        cls,
        domain: str | None,
        cluster_id: str | None,
        linked_resource_id: str | None,
    ) -> tuple[str | None, str | None]:
        if domain == "central_services":
            return None, None
        return cluster_id, linked_resource_id

    @classmethod
    def _apply_service_updates(
        cls,
        service: SystemStatusService,
        name: str | None,
        domain: str | None,
        cluster_id: str | None,
        linked_resource_id: str | None,
        display_rank: int | None,
        is_active: bool | None,
    ) -> None:
        if name is not None:
            service.name = name
        if domain is not None:
            service.domain = domain
        if display_rank is not None:
            service.display_rank = display_rank
        if is_active is not None:
            service.is_active = is_active
        if cluster_id is not None:
            service.cluster_id = cluster_id
        if linked_resource_id is not None:
            service.linked_resource_id = linked_resource_id
        if service.domain == "central_services":
            service.cluster_id = None
            service.linked_resource_id = None

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()

        services = db_manager.get_items(
            SystemStatusService,
            search_filter={"is_active": True},
            sort_by={"display_rank": 1},
        )

        if services is None:
            services = []

        return {"services": [service.json_repr() for service in services]}

    @classmethod
    def handle_post(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        name: str | None = None,
        domain: str | None = None,
        cluster_id: str | None = None,
        linked_resource_id: str | None = None,
        display_rank: int | None = None,
        is_active: bool | None = None,
        **kwargs
    ) -> dict[str, Any]:
        if path == "new":
            if name is None or domain is None:
                raise HTTPException(status_code=400, detail="Missing required fields")

            db_manager = DatabaseManager()
            cluster_id, linked_resource_id = cls._normalize_references(
                domain, cluster_id, linked_resource_id
            )
            cls._validate_references(db_manager, domain, cluster_id, linked_resource_id)

            service = SystemStatusService(
                name=name,
                cluster_id=cluster_id,
                linked_resource_id=linked_resource_id,
            )

            # the model handles default values, so only update the ones that are explicitly provided
            if domain is not None:
                service.domain = domain
            if display_rank is not None:
                service.display_rank = display_rank
            if is_active is not None:
                service.is_active = is_active

            return cls._save_result(db_manager.add_item(service))

        elif path is not None:
            db_manager = DatabaseManager()
            service = cls._get_service_or_404(db_manager, path)
            effective_domain = domain if domain is not None else service.domain
            effective_cluster_id = (
                cluster_id if cluster_id is not None else service.cluster_id
            )
            effective_linked_resource_id = (
                linked_resource_id
                if linked_resource_id is not None
                else service.linked_resource_id
            )
            effective_cluster_id, effective_linked_resource_id = (
                cls._normalize_references(
                    effective_domain,
                    effective_cluster_id,
                    effective_linked_resource_id,
                )
            )
            cls._validate_references(
                db_manager,
                effective_domain,
                effective_cluster_id,
                effective_linked_resource_id,
            )
            cls._apply_service_updates(
                service,
                name,
                domain,
                effective_cluster_id,
                effective_linked_resource_id,
                display_rank,
                is_active,
            )

            return cls._save_result(db_manager.add_item(service))
        else:
            raise HTTPException(status_code=404, detail="Not found")
