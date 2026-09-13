from re import sub
from string import Formatter
from typing import Any

from .base import EmailFormatter

from perseus.datamanager.Cluster import Cluster
from perseus.datamanager.DatabaseManager import DatabaseManager
from perseus.datamanager.Person import Person
from perseus.datamanager.Project import Project
from perseus.datamanager.Resource import Resource
from perseus.datamanager.ResourceValue import ResourceValue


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


class EmailPlaceholderFormatter(EmailFormatter):
    """
    Formats text containing project-related placeholders.

    Placeholders referencing the project, principal investigator (``pi``) or
    person of contact (``pc``) are resolved first, e.g. ``{project.abbreviation}``
    or ``{pi.lastname}``. Unknown placeholders are left intact so that a second
    pass can resolve custom attributes such as ``{greeting}`` or
    ``{requested_resources_list}``.

    The context (``pi``/``pc`` persons and the custom attributes) is built once
    so that multiple texts can be formatted without re-fetching them.
    """

    def __init__(self, project: Project):
        self._project = project
        self._db_manager = DatabaseManager()
        self._pi = self._db_manager.get_item(
            Person, oid=project.principal_investigator_id
        )
        self._pc = self._db_manager.get_item(Person, oid=project.person_of_contact_id)
        self._custom_format_attributes = self._build_custom_format_attributes(
            project, self._pi, self._pc
        )

    @staticmethod
    def _resource_list(resource_values: list[ResourceValue]) -> list[str]:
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
            phase = f"{rv.start.strftime('%d.%m.%Y')} - {rv.end.strftime('%d.%m.%Y')}"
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
                        f"{cluster.name}, {resource.name}: {(int(value) if value % 1 == 0 else value)}{f' {resource.display_unit}' if resource.display_unit is not None else ''}"
                    )
                except IndexError:
                    continue
            rows.append("")
        return rows[:-1]

    @staticmethod
    def _build_custom_format_attributes(
        project: Project,
        pi: Any,
        pc: Any,
    ) -> dict[str, str]:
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
                    f"Dear {pi.title if pi.title is not None else ''} {pi.firstname} {pi.lastname} and {pc.title if pc.title is not None else ''} {pc.firstname} {pc.lastname},",
                )
                if str(pi._id) != str(pc._id)
                else sub(" +", " ", f"Dear {pi.title} {pi.firstname} {pi.lastname},")
            )
        if project.start is not None:
            custom_format_attributes["start"] = project.start.strftime("%d.%m.%Y")
        if project.end is not None:
            custom_format_attributes["end"] = project.end.strftime("%d.%m.%Y")

        custom_format_attributes["requested_resources_list"] = "<br />".join(
            EmailPlaceholderFormatter._resource_list(project.requested_resources)
        )
        custom_format_attributes["granted_resources_list"] = "<br />".join(
            EmailPlaceholderFormatter._resource_list(project.granted_resources)
        )

        return custom_format_attributes

    def format(self, text: str | None) -> str | None:
        """
        Format the given text using project data.

        :param text: The text to format. ``None`` is returned unchanged.
        :type text: str | None
        :raises AttributeError: If a key cannot be formatted.
        :return: The formatted text.
        :rtype: str | None
        """
        if text is None:
            return None

        formatter_ignore = EmailTemplateFormatter(ignore_keyerror=True)
        formatter = EmailTemplateFormatter(ignore_keyerror=False)

        try:
            formatted = formatter_ignore.format(
                text, pi=self._pi, pc=self._pc, project=self._project
            )
            # format custom attributes
            formatted = formatter.format(formatted, **self._custom_format_attributes)
        except AttributeError as e:
            raise AttributeError(f"Cannot format email template! {e}")
        except KeyError as e:
            raise AttributeError(
                f'Cannot format email template! {e} does not exists. "project", "pi" and "pc" are available.'
            )
        except TypeError as e:
            raise AttributeError(f"Cannot format email template! Wrong format")

        return formatted
