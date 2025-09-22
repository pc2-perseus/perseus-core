import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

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

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class StoredStateMachine(DatabaseItem):

    state_machine_id: str
    state_machine: StateMachine

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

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
        return base

    @classmethod
    def load(cls, **kwargs) -> "StoredStateMachine":
        kwargs["state_machine"] = json.loads(
            kwargs["state_machine"], cls=StateMachineJSONDecoder
        )

        return StoredStateMachine(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = StoredStateMachine._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "state_machine_id", EndpointDocumentationPropertyType.STRING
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
            ]
        )
        return base
