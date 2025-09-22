from dataclasses import dataclass, field
from typing import Any

from .endpoint_documentation_property_schema import (
    endpoint_documentation_property_schema,
)
from .EndpointDocumentationProperty import EndpointDocumentationProperty


@dataclass
class EndpointDocumentationResponse:
    """
    This class represents the documentation of an endpoint response collection.

    :param data_type: The data type of the response
    :type data_type: str
    """

    data_type: str = "application/json"
    _responses: dict[int, Any] = field(default_factory=dict)

    @property
    def responses(self):
        # pylint: disable=C0116
        return self._responses

    def add_response(
        self,
        http_status_code: int,
        description: str,
        properties: list[EndpointDocumentationProperty],
        example: dict,
    ):
        """
        Adds a response entry.

        :param http_status_code: The HTTP status code
        :type http_status_code: int
        :param description: The description of the response
        :type description: str
        :param properties: The properties of the response object
        :type properties: list[EndpointDocumentationProperty]
        :param example: The example of the response as dict
        """
        self._responses[http_status_code] = {
            "created_by": "PERSEUS",
            "description": description,
            "content": {
                self.data_type: {
                    "schema": {
                        "type": "object",
                        "properties": endpoint_documentation_property_schema(
                            properties
                        ),
                        "example": example,
                        "title": None,
                    }
                }
            },
        }
