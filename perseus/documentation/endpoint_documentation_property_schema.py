from .EndpointDocumentationProperty import EndpointDocumentationProperty
from .EndpointDocumentationPropertyType import EndpointDocumentationPropertyType


def endpoint_documentation_property_schema(
    properties: list[EndpointDocumentationProperty], is_array_item: bool = False
) -> dict:
    """
    Generate an endpoint documentation property schema for the openapi documentation.

    :param properties: A list of properties
    :type properties: list[EndpointDocumentationProperty]
    :param is_array_item: Whether the given property list refers to an array item
    :type is_array_item: bool
    :return: The openapi specification as dictionary
    :rtype: dict
    """
    schema_properties: dict = {}
    for current_property in properties:
        array_items = None
        if (
            EndpointDocumentationPropertyType.ARRAY in current_property.types
            and current_property.items is not None
        ):
            array_items = endpoint_documentation_property_schema(
                [current_property.items], True
            )

        object_properties = None
        if (
            EndpointDocumentationPropertyType.OBJECT in current_property.types
            and current_property.properties is not None
        ):
            object_properties = endpoint_documentation_property_schema(
                list(current_property.properties)
            )
        schema_properties[current_property.name] = {
            "type": [t.value for t in current_property.types],
        }
        if array_items is not None:
            schema_properties[current_property.name]["items"] = array_items
        if object_properties is not None:
            schema_properties[current_property.name]["properties"] = object_properties
        if current_property.enum is not None:
            schema_properties[current_property.name]["enum"] = current_property.enum
        if current_property.const is not None:
            schema_properties[current_property.name]["const"] = current_property.const
    if is_array_item and len(properties) > 0 and len(schema_properties) > 0:
        return schema_properties[properties[0].name]
    return schema_properties
