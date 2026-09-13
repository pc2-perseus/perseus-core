from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from enum import Enum
from re import finditer
from dependency_injector.providers import Provider
from dependency_injector.wiring import Provide, inject
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .Project import Project
from ..utils import send_simple_email

if TYPE_CHECKING:
    from ..services.email_formatter import EmailFormatter


class EmailTemplateType(Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


@dataclass(kw_only=True)
class EmailTemplate(DatabaseItem):
    """
    This class represents an email template for external or internal mails.

    :param template_id: The id of the email template
    :type template_id: str
    :param name: The name of the email template
    :type name: str
    :param content: The mail content
    :type content: str
    :param email_template_type: Which type of email will be sent
    :type email_template_type: EmailTemplateType
    """

    template_id: str
    name: str
    content: str
    email_template_type: EmailTemplateType = EmailTemplateType.EXTERNAL

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = EmailTemplate._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "template_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "name", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "content",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "email_template_type",
                    EndpointDocumentationPropertyType.STRING,
                    enum=["EXTERNAL", "INTERNAL"],
                ),
            ]
        )

        return base

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["email_template_type"] = self.email_template_type.value
        return data

    @classmethod
    def load(cls, **kwargs) -> "EmailTemplate":
        kwargs["email_template_type"] = EmailTemplateType(kwargs["email_template_type"])
        return EmailTemplate(**kwargs)

    @inject
    def format_email_template(
        self,
        project: Project,
        email_formatter: Provider[EmailFormatter] = Provide["email_formatter.provider"],
    ) -> "EmailTemplate":
        """

        Format the email template content using project data from given Project().

        #### Example raw email template:
        ```
        Hello {pi.firstname} {pi.lastname} and {pc.firstname} {pc.lastname},
            your project {project.abbreviation} expires in 30 days!
        ```

        Args:
            project (Project): The project to be used for formatting the email template

        Raises:
            AttributeError: Throws an error if a key cannot be formatted

        Returns:
            EmailTemplate: email template object with formatted content
        """

        if isinstance(project, Project):
            self.content = email_formatter(project).format(self.content)

        return self

    def send(self, email_address: str, subject: str | None = None):
        send_simple_email(
            email_address, self.name if subject is None else subject, self.content
        )

    @staticmethod
    def validate_html(content: str) -> bool:

        allowed_html_tags = [
            "p",
            "h1",
            "h2",
            "h3",
            "h4",
            "strong",
            "i",
            "b",
            "small",
            "a",
            "ul",
            "ol",
            "li",
            "code",
            "hr",
            "br",
        ]

        allowed_html_attributes = ["style", "href"]

        all_html_tags = finditer(r"<\s*/?\s*([a-zA-Z0-9]+)([^>]*)>", content)

        for html_tag in all_html_tags:
            if html_tag.group(1).lower() not in allowed_html_tags:
                return False

            attr_matches = finditer(
                r'([a-zA-Z0-9\-]+)\s*=\s*(".*?"|\'.*?\')', html_tag.group(2)
            )
            for attr in attr_matches:
                attr_name = attr.group(1).lower()
                if attr_name not in allowed_html_attributes:
                    return False

        return True
