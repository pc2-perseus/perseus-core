from dataclasses import dataclass
from typing import Any
from enum import Enum
from re import finditer, sub
from string import Formatter
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)
from . import ResourceValue, Cluster

from .DatabaseItem import DatabaseItem
from .DatabaseManager import DatabaseManager
from .Project import Project
from .Person import Person
from .Resource import Resource
from ..utils import send_simple_email


class EmailTemplateType(Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


class EmailTemplateFormatter(Formatter):

    def __init__(self, ignore_keyerror=True):
        self.ignore_keyerror = ignore_keyerror
        super().__init__()

    def get_field(self, field_name, args, kwargs):
        try:
            object, first = super().get_field(field_name, args, kwargs)
        except KeyError:
            if self.ignore_keyerror is True:
                return "{" + field_name + "}", None

            return "None", None

        return object, first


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

    @staticmethod
    def __resource_list(resource_values: list[ResourceValue]) -> list[str]:
        db_manager = DatabaseManager()
        resources = db_manager.get_items(
            Resource,
            search_filter={"id": {"$in": [rv.resource_id for rv in resource_values]}},
        )
        if resources is None:
            return []
        clusters = db_manager.get_items(
            Cluster, search_filter={"id": {"$in": [r.cluster_id for r in resources]}}
        )
        if clusters is None:
            return []
        rows = []
        phases = {}
        for rv in resource_values:
            phase = f"{rv.start.strftime("%d.%m.%Y")} - {rv.end.strftime("%d.%m.%Y")}"
            if phase not in phases:
                phases[phase] = []
            phases[phase].append(rv)

        phases = dict(sorted(phases.items(), key=lambda p: p[0]))

        for phase in phases:
            rows.append(phase)
            phases[phase].sort(key=lambda rv: rv.resource_id)
            for rv in phases[phase]:
                try:
                    resource = [r for r in resources if r.id == rv.resource_id][0]
                    cluster = [c for c in clusters if c.id == resource.cluster_id][0]
                    value = rv.value / resource.display_unit_factor
                    rows.append(
                        f"{cluster.name}, {resource.name}: {(int(value) if value % 1 == 0 else value)}{f" {resource.display_unit}" if resource.display_unit is not None else ""}"
                    )
                except IndexError:
                    continue
            rows.append("")
        return rows[:-1]

    def format_email_template(self, project: Project) -> "EmailTemplate":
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

        db_manager = DatabaseManager()
        if isinstance(project, Project):
            pi = db_manager.get_item(Person, oid=project.principal_investigator_id)
            pc = db_manager.get_item(Person, oid=project.person_of_contact_id)

            # custom format attributes
            custom_format_attributes = {
                "oid": str(project.db_id),
                "greeting": "",
                "start": "",
                "end": "",
                "requested_resource_list": "",
                "granted_resource_list": "",
            }

            if pi is not None and pc is not None:
                custom_format_attributes["greeting"] = (
                    sub(
                        " +",
                        " ",
                        f"Dear {pi.title if pi.title is not None else ""} {pi.firstname} {pi.lastname} and {pc.title if pc.title is not None else ""} {pc.firstname} {pc.lastname},",
                    )
                    if str(pi._id) != str(pc._id)
                    else sub(
                        " +", " ", f"Dear {pi.title} {pi.firstname} {pi.lastname},"
                    )
                )
            if project.start is not None:
                custom_format_attributes["start"] = project.start.strftime("%d.%m.%Y")
            if project.end is not None:
                custom_format_attributes["end"] = project.start.strftime("%d.%m.%Y")

            custom_format_attributes["requested_resources_list"] = "<br />".join(
                EmailTemplate.__resource_list(project.requested_resources)
            )
            custom_format_attributes["granted_resources_list"] = "<br />".join(
                EmailTemplate.__resource_list(project.granted_resources)
            )

            try:
                formatter_ignore = EmailTemplateFormatter(ignore_keyerror=True)
                formatter = EmailTemplateFormatter(ignore_keyerror=False)

                self.content = formatter_ignore.format(
                    self.content, pi=pi, pc=pc, project=project
                )
                # format custom attributes
                self.content = formatter.format(
                    self.content, **custom_format_attributes
                )

            except AttributeError as e:
                raise AttributeError(f"Cannot format email template! {e}")
            except KeyError as e:
                raise AttributeError(
                    f'Cannot format email template! {e} does not exists. "project", "pi" and "pc" are available.'
                )
            except TypeError as e:
                raise AttributeError(f"Cannot format email template! Wrong format")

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
