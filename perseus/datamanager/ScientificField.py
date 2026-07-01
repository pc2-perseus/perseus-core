from dataclasses import dataclass
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseManager import DatabaseItem
from .dfg_classifications import dfg_classifications


@dataclass(kw_only=True)
class ScientificField(DatabaseItem):
    """
    This class represents a specific scientific field according to the classification system of the DFG.
    Currently supported versions: 2016, 2020

    :param version: The version of the DFG classification (usually the year of the release)
    :type version: str
    :param subject_id: The subject id according to the DFG classification
    :type subject_id: str
    """

    version: str
    subject_id: str

    @property
    def scientific_discipline(self) -> str | None:
        """
        Returns the name of the scientific discipline.

        :return: The name of the scientific discipline if available
        :rtype: str | None
        """
        if (
            self.version in dfg_classifications
            and self.subject_id in dfg_classifications[self.version]
            and "scientific_discipline"
            in dfg_classifications[self.version][self.subject_id]
        ):
            return dfg_classifications[self.version][self.subject_id][
                "scientific_discipline"
            ]

        return None

    @property
    def research_area(self) -> str | None:
        """
        Returns the name of the research area.

        :return: The name of the research area if available
        :rtype: str | None
        """
        if (
            self.version in dfg_classifications
            and self.subject_id in dfg_classifications[self.version]
            and "research_area" in dfg_classifications[self.version][self.subject_id]
        ):
            return dfg_classifications[self.version][self.subject_id]["research_area"]

        return None

    @property
    def name(self) -> str | None:
        """
        Returns the name of the scientific field / subject.

        :return: The name of the scientific field / subject if available
        :rtype: str | None
        """
        if (
            self.version in dfg_classifications
            and self.subject_id in dfg_classifications[self.version]
            and "name" in dfg_classifications[self.version][self.subject_id]
        ):
            return dfg_classifications[self.version][self.subject_id]["name"]

        return None

    def json_repr(self) -> dict[str, Any]:
        base = super().json_repr()
        base["name"] = self.name
        base["research_area"] = self.research_area
        base["scientific_discipline"] = self.scientific_discipline
        return base

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = ScientificField._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "version", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "subject_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base
