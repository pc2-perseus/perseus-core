from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass


@dataclass(kw_only=True)
class ResourceUsageAdditionalMetric(DatabaseItem):
    metric_id: str
    value: int | float
    contingent_factor: float | int = 1

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourceUsageAdditionalMetric._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "metric_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "contingent_factor", EndpointDocumentationPropertyType.NUMBER
                ),
            ]
        )
        return base


@dataclass(kw_only=True)
class ResourceUsageAdditionalResource(DatabaseItem):
    resource_id: str
    value: int | float
    contingent_factor: float | int = 1

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourceUsageAdditionalResource._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "resource_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "value", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "contingent_factor", EndpointDocumentationPropertyType.NUMBER
                ),
            ]
        )
        return base


@dataclass(kw_only=True)
class ResourceUsage(DatabaseItem):
    project_oid: str
    compute_project_id: str
    resource_id: str
    start: datetime
    end: datetime
    value: float | int
    contingent_factor: float | int = 1
    user: str | None = None
    partition: str | None = None
    priority: str | None = None
    additional_metrics: list[ResourceUsageAdditionalMetric] = field(
        default_factory=list
    )
    additional_resources: list[ResourceUsageAdditionalResource] = field(
        default_factory=list
    )
    additional_data: dict[str, Any] = field(default_factory=dict)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat()
        data["additional_metrics"] = [
            metric.db_repr() for metric in self.additional_metrics
        ]
        data["additional_resources"] = [
            resource.db_repr() for resource in self.additional_resources
        ]
        return data

    @classmethod
    def load(cls, **kwargs) -> "ResourceUsage":
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
        kwargs["end"] = datetime.fromisoformat(kwargs["end"])

        kwargs["additional_metrics"] = [
            ResourceUsageAdditionalMetric.load(
                **kwargs_by_dataclass(ResourceUsageAdditionalMetric, **data)
            )
            for data in kwargs["additional_metrics"]
        ]

        kwargs["additional_resources"] = [
            ResourceUsageAdditionalResource.load(
                **kwargs_by_dataclass(ResourceUsageAdditionalResource, **data)
            )
            for data in kwargs["additional_resources"]
        ]

        return ResourceUsage(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ResourceUsage._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "compute_project_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "resource_id", EndpointDocumentationPropertyType.STRING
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
                EndpointDocumentationProperty(
                    "contingent_factor", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "priority",
                    EndpointDocumentationPropertyType.STRING,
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
                    "additional_metrics",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourceUsageAdditionalMetric.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "additional_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourceUsageAdditionalResource.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "additional_data",
                    EndpointDocumentationPropertyType.OBJECT,
                ),
            ]
        )

        return base

    def total_contingent(self) -> float:
        return (
            self.value * self.contingent_factor
            + sum(
                [
                    metric.value * metric.contingent_factor
                    for metric in self.additional_metrics
                ]
            )
            + sum(
                [
                    resource.value * resource.contingent_factor
                    for resource in self.additional_resources
                ]
            )
        )
