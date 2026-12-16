from dataclasses import dataclass
from datetime import date

from perseus import config

from .endpoint_documentation_property_schema import (
    endpoint_documentation_property_schema,
)
from .EndpointDocumentationParameter import EndpointDocumentationParameter
from .EndpointDocumentationProperty import EndpointDocumentationProperty
from .EndpointDocumentationResponse import EndpointDocumentationResponse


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
    :param deprecated: Whether the endpoint is deprecated
    :type deprecated: bool
    :param deprecated_date: Date when the endpoint was deprecated
    :type deprecated_date: date | None
    :param deprecated_replacement: Replacement endpoint
    :type deprecated_replacement: str | None
    :param deprecated_removal_version: Version in which the endpoint is planned to be removed
    :type deprecated_removal_version: str | None
    :param deprecated_removal_date: Planned removal date
    :type deprecated_removal_date: date | None
    :param deprecated_note: Optional deprecation reason or migration hint
    :type deprecated_note: str | None
    """

    endpoint: str
    title: str
    request_body: EndpointDocumentationProperty | None
    responses: EndpointDocumentationResponse
    parameters: list[EndpointDocumentationParameter]
    deprecated: bool
    deprecated_date: date | None
    deprecated_replacement: str | None
    deprecated_removal_version: str | None
    deprecated_removal_date: date | None
    deprecated_note: str | None

    def __init__(
        self,
        endpoint: str,
        title: str,
        request_body: EndpointDocumentationProperty | None = None,
        responses: EndpointDocumentationResponse | None = None,
        deprecated: bool = False,
        deprecated_date: date | None = None,
        deprecated_replacement: str | None = None,
        deprecated_removal_version: str | None = None,
        deprecated_removal_date: date | None = None,
        deprecated_note: str | None = None,
    ):
        # pylint: disable=W0231
        self.endpoint = endpoint
        self.title = title
        self.request_body = request_body

        if responses is None:
            responses = EndpointDocumentationResponse()

        self.responses = responses
        self.parameters = []

        self.deprecated = deprecated
        self.deprecated_date = deprecated_date
        self.deprecated_replacement = deprecated_replacement
        self.deprecated_removal_version = deprecated_removal_version
        self.deprecated_removal_date = deprecated_removal_date
        self.deprecated_note = deprecated_note

        if not self.deprecated and any(
            value is not None
            for value in (
                self.deprecated_date,
                self.deprecated_replacement,
                self.deprecated_removal_version,
                self.deprecated_removal_date,
                self.deprecated_note,
            )
        ):
            raise ValueError("Deprecation metadata requires deprecated=True.")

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

        self.responses.add_response(
            http_status_code,
            description,
            properties,
            example,
        )

    def add_parameter(
        self,
        parameter: EndpointDocumentationParameter,
    ):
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
            and self.endpoint not in config.ACCESS_WITHOUT_AUTHORIZATION
            and self.endpoint not in ["/login", "/validate", "/version"]
        ):
            self.add_response(
                401,
                "Unauthorized - User needs to login to access this resource",
            )

        if (
            403 not in self.responses.responses
            and self.endpoint not in config.ACCESS_WITHOUT_AUTHORIZATION
            and self.endpoint not in ["/login", "/validate", "/version", "/logout"]
        ):
            self.add_response(
                403,
                "Forbidden - User has no permission to access this resource",
            )

        if self.request_body is not None and 422 not in self.responses.responses:
            self.add_response(
                422,
                "Unprocessable Entity - Payload is incorrect",
            )

        schema_parameters = []

        for parameter in self.parameters:
            to_add = {
                "name": parameter.name,
                "in": parameter.parameter_type,
                "required": parameter.required,
                "schema": {
                    "type": parameter.property_type.value,
                },
                "description": parameter.description,
            }

            if parameter.enum is not None:
                to_add["enum"] = parameter.enum

            schema_parameters.append(to_add)

        schema = {
            "summary": self.title,
            "requestBody": (
                {
                    "content": {
                        "application/json": {
                            "schema": endpoint_documentation_property_schema(
                                [self.request_body],
                                True,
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

        if self.deprecated:
            schema["deprecated"] = True

        return schema

    def get_deprecation_description(self) -> str | None:
        """
        Returns the deprecation information formatted for the OpenAPI description.

        :return: The formatted deprecation description
        :rtype: str | None
        """
        if not self.deprecated:
            return None

        details = ["Deprecated."]

        if self.deprecated_date is not None:
            details.append(f"Deprecated since: {self.deprecated_date.isoformat()}")

        if self.deprecated_replacement is not None:
            details.append(f"Replacement: {self.deprecated_replacement}")

        if self.deprecated_removal_version is not None:
            details.append(
                f"Planned removal version: {self.deprecated_removal_version}"
            )

        if self.deprecated_removal_date is not None:
            details.append(
                f"Planned removal date: {self.deprecated_removal_date.isoformat()}"
            )

        if self.deprecated_note is not None:
            details.append(self.deprecated_note)

        return "\n\n".join(details)
