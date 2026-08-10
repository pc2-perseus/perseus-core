import json
from dataclasses import dataclass, field, fields
from datetime import datetime
from typing import Any, Self

from perseus.state_machine import (
    StateMachine,
    StateMachineJSONDecoder,
    StateMachineJSONEncoder,
)

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .ComputeProject import ComputeProject
from .DatabaseItem import DatabaseItem
from .Funding import Funding
from .PublicInformation import PublicInformation
from .ResourceValue import ResourceValue
from .kwargs_by_dataclass import kwargs_by_dataclass
from .LimitValue import LimitValue
from .ScientificField import ScientificField
from .Source import Source
from .Publication import Publication
from .DataDeletionPeriod import DataDeletionPeriod


@dataclass(kw_only=True)
class Project(DatabaseItem):
    """
    This class represents a project inside PERSEUS.
    It is the main resource that is used inside services and states.

    :param abbreviation: The abbreviation of the project
    :type abbreviation: str | None
    :param title: The title of the project
    :type title: str
    :param description: A short description of the project
    :type description: str | None
    :param project_type: The type of the project
    :type project_type: str
    :param source: The sources of the project (proposals, extension proposals, ...)
    :type source: list[Source]
    :param affiliation_id: The id of the affiliation the project belongs to
    :type affiliation_id: str
    :param principal_investigator_id: The id of the principal investigator of the project
    :type principal_investigator_id: str
    :param person_of_contact_id: The id of the person of contact for the project
    :type person_of_contact_id: str
    :param member_ids: The ids of the members that are allowed to work on the project
    :type member_ids: list[str]
    :param scientific_fields: The scientific fields of the project
    :type scientific_fields: list[ScientificField]
    :param start: The start of the project
    :type start: datetime
    :param end: The end of the project
    :type end: datetime
    :param requested_resources: The resources of the project
    :type requested_resources: list[ResourceValue]
    :param granted_resources: The granted resources of the project
    :type granted_resources: list[ResourceValue]
    :param requested_limits: The requested limits of the project
    :type requested_limits: list[LimitValue]
    :param granted_limits: The limits of the project
    :type granted_limits: list[LimitValue]
    :param compute_projects: All compute projects associated with this project
    :type compute_projects: list[ComputeProject]
    :param publications: All publications associated with this project
    :type publications: list[Publication]
    :param data_deletion_periods: Data deletion periods for this project
    :type data_deletion_periods: list[DataDeletionPeriod]
    :param funding: The funding agencies this project receives funding from
    :type funding: list[Funding]
    :param public_information: The publicly visible information about this project
    :type public_information: PublicInformation
    :param state_machine: The state machine of the project
    :type state_machine: StateMachine
    :param custom_fields: The custom fields of the project, specified by services and states
    :type custom_fields: dict[str, Any]
    :param is_active: Whether the project is active or not
    :type is_active: bool
    """

    # pylint: disable=too-many-instance-attributes

    abbreviation: str | None
    title: str | None
    description: str | None
    project_type: str | None
    call: str | None = None
    source: Source | None
    affiliation_id: str | None
    principal_investigator_id: str | None
    person_of_contact_id: str | None
    member_ids: list[str] = field(default_factory=list)
    scientific_fields: list[ScientificField]
    start: datetime | None
    end: datetime | None
    requested_resources: list[ResourceValue] = field(default_factory=list)
    granted_resources: list[ResourceValue] = field(default_factory=list)
    requested_limits: list[LimitValue] = field(default_factory=list)
    granted_limits: list[LimitValue] = field(default_factory=list)
    compute_projects: list[ComputeProject] = field(default_factory=list)
    publications: list[Publication] = field(default_factory=list)
    data_deletion_periods: list[DataDeletionPeriod] = field(default_factory=list)
    funding: list[Funding] = field(default_factory=list)
    public_information: PublicInformation = field(default_factory=PublicInformation)
    state_machine: StateMachine
    custom_fields: dict[str, Any] = field(default_factory=dict)
    is_active: bool = False

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        if data["source"] is not None:
            data["source"] = self.source.db_repr()

        data["scientific_fields"] = [
            scientific_field.db_repr() for scientific_field in self.scientific_fields
        ]

        if data["start"] is not None:
            data["start"] = self.start.isoformat()

        if data["end"] is not None:
            data["end"] = self.end.isoformat()

        data["requested_resources"] = [
            requested_resource.db_repr()
            for requested_resource in self.requested_resources
        ]
        data["granted_resources"] = [
            granted_resource.db_repr() for granted_resource in self.granted_resources
        ]

        data["requested_limits"] = [
            requested_limit.db_repr() for requested_limit in self.requested_limits
        ]
        data["granted_limits"] = [
            granted_limit.db_repr() for granted_limit in self.granted_limits
        ]
        data["compute_projects"] = [
            compute_project.db_repr() for compute_project in self.compute_projects
        ]
        data["publications"] = [
            publication.db_repr() for publication in self.publications
        ]
        data["data_deletion_periods"] = [
            data_deletion_period.db_repr()
            for data_deletion_period in self.data_deletion_periods
        ]
        data["funding"] = [funding.db_repr() for funding in self.funding]
        data["public_information"] = self.public_information.db_repr()

        data["state_machine"] = json.dumps(
            self.state_machine, cls=StateMachineJSONEncoder
        )

        return data

    def json_repr(self) -> dict[str, Any]:
        base = super().json_repr()
        base["state_machine"] = {
            "current_states": self.state_machine.current_states(),
            "events": [
                {
                    "state_id": event.state_id,
                    "value": event.value,
                    "comment": event.comment,
                    "by": event.by,
                    "occurred": (
                        event.occurred.isoformat()
                        if isinstance(event.occurred, datetime)
                        else event.occurred
                    ),
                    "state_overwrite": event.state_overwrite,
                }
                for event in self.state_machine.events
            ],
            "graph": self.state_machine.to_mermaid(),
        }
        base["scientific_fields"] = [sf.json_repr() for sf in self.scientific_fields]
        return base

    def emit_events_update(self, old: Self):
        from perseus.utils.signals.create_and_send_signal import (  # noqa: PLC0415
            DatabaseItemEventType,
            create_and_send_signal,
        )  # lazy import to avoid circular imports

        def comparable_value(value: Any) -> Any:
            # Compare nested domain objects by their database representation so
            # changes inside list entries, e.g. compute_projects, are detected.
            if isinstance(value, StateMachine):
                return json.dumps(value, cls=StateMachineJSONEncoder)
            if hasattr(value, "db_repr"):
                return comparable_value(value.db_repr())
            if isinstance(value, dict):
                return {key: comparable_value(item) for key, item in value.items()}
            if isinstance(value, list):
                return [comparable_value(item) for item in value]
            return value

        changed = False
        for project_field in fields(self):
            field_name = project_field.name
            old_value = getattr(old, field_name)
            new_value = getattr(self, field_name)

            if comparable_value(old_value) == comparable_value(new_value):
                continue

            changed = True

            # Attribute-specific signals let receivers subscribe only to the
            # Project fields they care about.
            create_and_send_signal(
                self,
                f"{self.__class__.__name__}.{DatabaseItemEventType.UPDATE.value}.{field_name}",
                payload={
                    "object": self,
                    "attribute": field_name,
                    "old": old_value,
                    "new": new_value,
                },
            )

        if changed:
            # Keep the generic update signal for receivers that want to react to
            # any Project change without subscribing to every field separately.
            super().emit_events_update(old)

    @classmethod
    def load(cls, **kwargs) -> "Project":
        if kwargs["source"] is not None:
            kwargs["source"] = Source.load(
                **kwargs_by_dataclass(Source, **kwargs["source"])
            )

        kwargs["scientific_fields"] = [
            ScientificField.load(**kwargs_by_dataclass(ScientificField, **data))
            for data in kwargs["scientific_fields"]
        ]

        if kwargs["start"] is not None:
            kwargs["start"] = datetime.fromisoformat(kwargs["start"])

        if kwargs["end"] is not None:
            kwargs["end"] = datetime.fromisoformat(kwargs["end"])

        kwargs["requested_resources"] = [
            ResourceValue.load(**kwargs_by_dataclass(ResourceValue, **data))
            for data in kwargs["requested_resources"]
        ]

        kwargs["granted_resources"] = [
            ResourceValue.load(**kwargs_by_dataclass(ResourceValue, **data))
            for data in kwargs["granted_resources"]
        ]

        kwargs["requested_limits"] = [
            LimitValue.load(**kwargs_by_dataclass(LimitValue, **data))
            for data in kwargs["requested_limits"]
        ]

        kwargs["granted_limits"] = [
            LimitValue.load(**kwargs_by_dataclass(LimitValue, **data))
            for data in kwargs["granted_limits"]
        ]

        kwargs["compute_projects"] = [
            ComputeProject.load(**kwargs_by_dataclass(ComputeProject, **data))
            for data in kwargs["compute_projects"]
        ]

        kwargs["publications"] = [
            Publication.load(**kwargs_by_dataclass(Publication, **data))
            for data in kwargs["publications"]
        ]

        kwargs["data_deletion_periods"] = [
            DataDeletionPeriod.load(**kwargs_by_dataclass(DataDeletionPeriod, **data))
            for data in kwargs["data_deletion_periods"]
        ]

        # Old projects in the database do not have these attributes yet, so they
        # fall back to the defaults defined in the dataclass.
        kwargs["funding"] = [
            Funding.load(**kwargs_by_dataclass(Funding, **data))
            for data in kwargs.get("funding", [])
        ]

        if kwargs.get("public_information") is not None:
            kwargs["public_information"] = PublicInformation.load(
                **kwargs_by_dataclass(PublicInformation, **kwargs["public_information"])
            )
        else:
            kwargs.pop("public_information", None)

        kwargs["state_machine"] = json.loads(
            kwargs["state_machine"], cls=StateMachineJSONDecoder
        )

        return Project(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Project._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "abbreviation",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "description",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "project_type",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "call",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                Source.openapi_documentation_property(
                    include_id=True,
                    include_files=True,
                    include_file_tags=True,
                    accept_null=True,
                ),
                EndpointDocumentationProperty(
                    "affiliation_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "principal_investigator_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "person_of_contact_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "member_ids",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "scientific_fields",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ScientificField.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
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
                    "requested_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourceValue.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "granted_resources",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ResourceValue.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "requested_limits",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=LimitValue.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "granted_limits",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=LimitValue.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "compute_projects",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=ComputeProject.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "publications",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Publication.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "data_deletion_periods",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=DataDeletionPeriod.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                EndpointDocumentationProperty(
                    "funding",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Funding.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                PublicInformation.openapi_documentation_property(
                    include_id=True,
                    include_files=True,
                    include_file_tags=True,
                    property_name="public_information",
                ),
                EndpointDocumentationProperty(
                    "state_machine",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[
                        EndpointDocumentationProperty(
                            "current_states",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "graph",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "events",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items",
                                EndpointDocumentationPropertyType.OBJECT,
                                properties=[
                                    EndpointDocumentationProperty(
                                        "state_id",
                                        EndpointDocumentationPropertyType.STRING,
                                    ),
                                    EndpointDocumentationProperty(
                                        "value",
                                        EndpointDocumentationPropertyType.ARRAY,
                                        items=EndpointDocumentationProperty(
                                            "items",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                    ),
                                    EndpointDocumentationProperty(
                                        "comment",
                                        EndpointDocumentationPropertyType.STRING,
                                        EndpointDocumentationPropertyType.NULL,
                                    ),
                                    EndpointDocumentationProperty(
                                        "by",
                                        EndpointDocumentationPropertyType.STRING,
                                        EndpointDocumentationPropertyType.NULL,
                                    ),
                                    EndpointDocumentationProperty(
                                        "occurred",
                                        EndpointDocumentationPropertyType.STRING,
                                    ),
                                    EndpointDocumentationProperty(
                                        "state_overwrite",
                                        EndpointDocumentationPropertyType.STRING,
                                        EndpointDocumentationPropertyType.NULL,
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
                EndpointDocumentationProperty(
                    "custom_fields",
                    EndpointDocumentationPropertyType.OBJECT,
                ),
                EndpointDocumentationProperty(
                    "is_active",
                    EndpointDocumentationPropertyType.BOOLEAN,
                ),
            ]
        )
        return base
