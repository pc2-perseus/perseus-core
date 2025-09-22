from dataclasses import dataclass
from typing import Union

from .EndpointDocumentationPropertyType import \
    EndpointDocumentationPropertyType


@dataclass
class EndpointDocumentationProperty:
    """
    This class represents an endpoint documentation property.

    :param name: The name of the property
    :type name: str
    :param *types: THe possible types for the property
    :type *types: EndpointDocumentationPropertyType
    :param enum: A list of possible values if the property is an enum
    :type enum: list[str | int | float, ...] | None
    :param const: The value of this property if it is a constant
    :type const: str | int | float | None
    :param items: A description of the property's items if it is an array
    :type items: EndpointDocumentationProperty | None
    :param properties: A description of the property's properties if it is an object
    :type properties: EndpointDocumentationProperty | None
    """

    name: str
    types: tuple[EndpointDocumentationPropertyType, ...]
    enum: list[str | int | float, ...] | None = None
    const: str | int | float | None = None
    items: Union["EndpointDocumentationProperty", None] = None
    properties: list["EndpointDocumentationProperty"] | None = None

    def __init__(self, name: str, *types: EndpointDocumentationPropertyType, **kwargs):
        self.name = name
        self.types = types
        if "enum" in kwargs:
            self.enum = kwargs["enum"]
        if "const" in kwargs:
            self.const = kwargs["const"]
        if "items" in kwargs:
            self.items = kwargs["items"]
        if "properties" in kwargs:
            self.properties = kwargs["properties"]
