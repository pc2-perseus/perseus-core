from dataclasses import dataclass

from perseus import config

from .endpoint_documentation_property_schema import (
    endpoint_documentation_property_schema,
)
from .EndpointDocumentationProperty import EndpointDocumentationProperty
from .EndpointDocumentationResponse import EndpointDocumentationResponse
from .EndpointDocumentationParameter import EndpointDocumentationParameter


@dataclass
class EndpointDocumentation:
    """
    This class holds the openapi documentation for a specific endpoint.

    :param endpoint: The endpoint path
    :type endpoint: str
    :param title: The title of the underlying operation
    :type title: str
    :param request_body: The expected payload on this endpoint
    :type request_body: EndpointDocumentationProperty | None
    :param responses: All responses possible
    :type responses: EndpointDocumentationResponse
    """

    endpoint: str
    title: str
    request_body: EndpointDocumentationProperty | None
    responses: EndpointDocumentationResponse
    parameters: list[EndpointDocumentationParameter]

    def __init__(
        self,
        endpoint: str,
        title: str,
        request_body: EndpointDocumentationProperty | None = None,
        responses: EndpointDocumentationResponse | None = None,
    ):
        # pylint: disable=W0231
        self.endpoint = endpoint
        self.title = title
        self.request_body = request_body
        if responses is None:
            responses = EndpointDocumentationResponse()
        self.responses = responses
        self.parameters = []

    def add_response(
        self,
        http_status_code: int,
        description: str,
        properties: list[EndpointDocumentationProperty] | None = None,
        example: dict | None = None,
    ):
        """
        Adds a response to the endpoint documentation

        :param http_status_code: The HTTP status code
        :type http_status_code: int
        :param description: The description of the response
        :type description: str
        :param properties: The properties of the response object
        :type properties: list[EndpointDocumentationProperty] | None
        :param example: The example of the response as dict
        """
        if properties is None:
            properties = []
        if example is None:
            example = {}
        self.responses.add_response(http_status_code, description, properties, example)

    def add_parameter(self, parameter: EndpointDocumentationParameter):
        """
        Adds a parameter to the endpoint documentation

        :param parameter: The parameter
        :type parameter: EndpointDocumentationParameter
        """
        self.parameters.append(parameter)

    def to_openapi(self) -> dict:
        """
        Returns the openapi schema of this endpoint documentation

        :return: The openapi schema of this endpoint documentation
        :rtype: dict
        """
        if (
            401 not in self.responses.responses
            and (self.endpoint not in config.ACCESS_WITHOUT_AUTHORIZATION)
            and self.endpoint not in ["/login", "/validate", "/version"]
        ):
            self.add_response(
                401, "Unauthorized - User needs to login to access this resource"
            )

        if (
            403 not in self.responses.responses
            and (self.endpoint not in config.ACCESS_WITHOUT_AUTHORIZATION)
            and self.endpoint not in ["/login", "/validate", "/version", "/logout"]
        ):
            self.add_response(
                403, "Forbidden - User has no permission to access this resource"
            )

        if self.request_body is not None and 422 not in self.responses.responses:
            self.add_response(422, "Unprocessable Entity - Payload is incorrect")

        schema_parameters = []
        for parameter in self.parameters:
            to_add = {
                "name": parameter.name,
                "in": parameter.parameter_type,
                "required": parameter.required,
                "schema": {"type": parameter.property_type.value},
                "description": parameter.description,
            }
            if parameter.enum is not None:
                to_add["enum"] = parameter.enum
            schema_parameters.append(to_add)

        return {
            "summary": self.title,
            "requestBody": (
                {
                    "content": {
                        "application/json": {
                            "schema": endpoint_documentation_property_schema(
                                [self.request_body], True
                            )
                        }
                    }
                }
                if self.request_body is not None
                else None
            ),
            "responses": self.responses.responses,
            "parameters": schema_parameters,
        }
