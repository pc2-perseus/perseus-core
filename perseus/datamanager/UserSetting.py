from typing import Any
from dataclasses import dataclass

from perseus.datamanager.DatabaseItem import DatabaseItem
from perseus.frontend_form import FrontendFormElement

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class UserSetting(DatabaseItem):
    """
    This class represents an entry for a user setting.

    :param setting_id: The id of the setting
    :type setting_id: str
    :param name: The name of the setting
    :type name: str
    :param form_element: The form element used in the frontend to display this setting
    :type form_element: FrontendFormElement | dict[str, Any]
    """

    setting_id: str
    name: str
    form_element: FrontendFormElement | dict[str, Any]

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        if isinstance(self.form_element, FrontendFormElement):
            data["form_element"] = self.form_element.json_repr()
        return data

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = UserSetting._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "setting_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "form_element",
                    EndpointDocumentationPropertyType.OBJECT,
                ),
            ]
        )
        return base
