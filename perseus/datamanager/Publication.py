from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass


PublicationDetailsSource = Literal["semanticscholar", "crossref", "bibtex"]

PublicationType = Literal["doi", "bibtex"]


@dataclass(kw_only=True)
class PublicationDetails(DatabaseItem):
    source: PublicationDetailsSource
    title: str | None = None
    authors: list[str] = field(default_factory=list)
    abstract: str | None = None
    venue: str | None = None
    publisher: str | None = None
    year: int | None = None
    citation_count: int | None = None
    journal: str | None = None
    bibtex: str | None = None
    created: datetime | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["created"] = self.created.isoformat() if self.created is not None else None
        return data

    @classmethod
    def load(cls, **kwargs) -> "PublicationDetails":
        kwargs["created"] = (
            datetime.fromisoformat(kwargs["created"])
            if "created" in kwargs and kwargs["created"] is not None
            else None
        )

        return PublicationDetails(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = PublicationDetails._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "source", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "authors",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "abstract",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "venue",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "publisher",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "year",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "citation_count",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "journal",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "bibtex",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "created",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base


@dataclass(kw_only=True)
class Publication(DatabaseItem):
    """
    This class represents a scientific publication.

    :param type: The type of the publication
    :type type: str
    :param content: The content of the publication (depending on the type)
    :type content: str
    :param details: Fetched details about the publication
    :type details: PublicationDetails
    """

    type: PublicationType
    content: str
    details: list[PublicationDetails] = field(default_factory=list)

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["details"] = [item.db_repr() for item in self.details]
        return data

    @classmethod
    def load(cls, **kwargs) -> "Publication":
        kwargs["details"] = (
            [
                PublicationDetails.load(
                    **kwargs_by_dataclass(PublicationDetails, **data)
                )
                for data in kwargs["details"]
            ]
            if "details" in kwargs
            else []
        )

        return Publication(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Publication._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "type", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "content", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "details",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=PublicationDetails.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
            ]
        )
        return base
