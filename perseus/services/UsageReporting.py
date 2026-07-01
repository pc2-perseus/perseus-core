from datetime import datetime, timedelta
from random import random
from typing import Any

from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)
from perseus.datamanager import (
    DatabaseManager,
    Project,
    Resource,
    ResourceUsageAdditionalMetric,
    ResourceUsageAdditionalResource,
    ResourceUsage,
)

from .BaseService import BaseService


class UsageReporting(BaseService):
    @classmethod
    def initialize(cls):
        UsageReporting.add_permission(CoreRoleName.OWNER)
        UsageReporting.add_permission(CoreRoleName.CLUSTER_ADMIN)

        post_doc = EndpointDocumentation(
            "{project_oid}", "Add new usage data to project"
        )
        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                "path",
                EndpointDocumentationPropertyType.STRING,
                "The object id of the project",
                required=True,
            )
        )

        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "compute_project_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "resource_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "start",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "end",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "value",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "contingent_factor",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "user",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "partition",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "priority",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "additional_metrics",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "metric_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value", EndpointDocumentationPropertyType.NUMBER
                            ),
                            EndpointDocumentationProperty(
                                "contingent_factor",
                                EndpointDocumentationPropertyType.NUMBER,
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "additional_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "resource_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "value", EndpointDocumentationPropertyType.NUMBER
                            ),
                            EndpointDocumentationProperty(
                                "contingent_factor",
                                EndpointDocumentationPropertyType.NUMBER,
                            ),
                        ],
                    ),
                ),
                EndpointDocumentationProperty(
                    "additional_data",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "priority",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Usage data was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        UsageReporting.add_post_documentation(post_doc)

    @classmethod
    def handle_post(
        cls,
        path: str,
        compute_project_id: str | None = None,
        resource_id: str | None = None,
        start: str | None = None,
        end: str | None = None,
        value: float | int | None = None,
        contingent_factor: float | int | None = None,
        user: str | None = None,
        partition: str | None = None,
        priority: str | None = None,
        additional_metrics: list[dict[str, Any]] | None = None,
        additional_resources: list[dict[str, Any]] | None = None,
        additional_data: dict[str, Any] | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if (
            compute_project_id is None
            or resource_id is None
            or start is None
            or value is None
        ):
            return {"result": False}
        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=path)
        if project is None:
            return {"result": False}
        if compute_project_id not in [
            cp.compute_project_id for cp in project.compute_projects
        ]:
            return {"result": False}

        resource = db_manager.get_item(Resource, search_filter={"id": resource_id})
        if resource is None:
            return {"result": False}

        if end is None:
            end = start

        try:
            start = datetime.fromisoformat(start)
            end = datetime.fromisoformat(end)
        except (ValueError, TypeError):
            return {"result": False}

        if contingent_factor is None:
            contingent_factor = 1

        real_additional_metrics = []
        if additional_metrics is not None:
            for item in additional_metrics:
                try:
                    real_additional_metrics.append(
                        ResourceUsageAdditionalMetric(**item)
                    )
                except Exception:
                    return {"result": False}

        real_additional_resources = []
        if additional_resources is not None:
            for item in additional_resources:
                try:
                    real_additional_resources.append(
                        ResourceUsageAdditionalResource(**item)
                    )
                except Exception:
                    return {"result": False}

        if additional_data is None:
            additional_data = {}

        usage_lookup = db_manager.get_item(
            ResourceUsage,
            search_filter={
                "project_oid": str(project.db_id),
                "compute_project_id": compute_project_id,
                "resource_id": resource_id,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "user": user,
                "partition": partition,
                "priority": priority,
            },
        )

        if usage_lookup is not None:
            usage_lookup.value = value
            usage_lookup.contingent_factor = contingent_factor
            usage_lookup.additional_metrics = real_additional_metrics
            usage_lookup.additional_resources = real_additional_resources
            usage_lookup.additional_data = additional_data
            return {"result": db_manager.add_item(usage_lookup) is not None}

        usage = ResourceUsage(
            project_oid=str(project.db_id),
            compute_project_id=compute_project_id,
            resource_id=resource_id,
            start=start,
            end=end,
            value=value,
            contingent_factor=contingent_factor,
            user=user,
            partition=partition,
            priority=priority,
            additional_metrics=real_additional_metrics,
            additional_resources=real_additional_resources,
            additional_data=additional_data,
        )

        return {"result": db_manager.add_item(usage) is not None}
