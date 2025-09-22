from dataclasses import dataclass
from typing import Literal

from .EndpointDocumentationPropertyType import EndpointDocumentationPropertyType

EndpointDocumentationParameterType = Literal["path", "query"]


@dataclass
class EndpointDocumentationParameter:
    """
    This class represents an endpoint documentation parameter.

    :param name: The name of the parameter
    :type name: str
    :param parameter_type: The type of the parameter
    :type parameter_type: EndpointDocumentationParameterType
    :param property_type: The data type of the parameter
    :type property_type: EndpointDocumentationPropertyType
    :param description: The description of the parameter
    :type description: str
    :param required: Whether the parameter is required
    :type required: bool
    """

    name: str
    parameter_type: EndpointDocumentationParameterType
    property_type: EndpointDocumentationPropertyType
    description: str = ""
    required: bool = False
    enum: list[str | int | float] | None = None
