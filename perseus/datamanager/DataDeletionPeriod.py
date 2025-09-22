from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from perseus.datamanager.DatabaseItem import DatabaseItem
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


class DataDeletionKey(Enum):
    ABBREVIATION = "abbreviation"
    TITLE = "title"
    DESCRIPTION = "description"
    PROJECT_TYPE = "project_type"
    CALL = "call"
    SOURCE = "source"
    SOURCE_RAW = "source_raw"
    AFFILIATION = "affiliation"
    PRINCIPAL_INVESTIGATOR = "principal_investigator"
    PERSON_OF_CONTACT = "person_of_contact"
    MEMBER_IDS = "member_ids"
    SCIENTIFIC_FIELDS = "scientific_fields"
    START = "start"
    END = "end"
    CUSTOM_FIELDS = "custom_fields"


@dataclass(kw_only=True)
class DataDeletionEntry(DatabaseItem):
    """
    This class holds an entry for performing data deletion at a certain time.

    :param project_oid: The project's ObjectId
    :type project_oid: str
    :param key: Which data should be deleted
    :type key: DataDeletionKey
    :param deletion_date: When the data should be deleted
    :type deletion_date: datetime
    """

    project_oid: str
    key: DataDeletionKey
    deletion_date: datetime

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["key"] = self.key.value
        data["deletion_date"] = self.deletion_date.isoformat()

        return data

    @classmethod
    def load(cls, **kwargs) -> "DataDeletionEntry":
        kwargs["key"] = DataDeletionKey(kwargs["key"])
        kwargs["deletion_date"] = datetime.fromisoformat(kwargs["deletion_date"])
        return DataDeletionEntry(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = DataDeletionEntry._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "key", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "deletion_date",
                    EndpointDocumentationPropertyType.STRING,
                ),
            ]
        )
        return base


@dataclass(kw_only=True)
class DataDeletionPeriod(DatabaseItem):
    """
    This class contains information when to delete which element from a project.

    :param state_id: What state should trigger data deletion
    :type state_id: str | None
    :param key: What project data should be deleted
    :type key: DataDeletionKey
    :param additional_period: At what time after the trigger the data deletion is performed
    :type additional_period: timedelta | None
    """

    state_id: str
    key: DataDeletionKey
    additional_period: timedelta | None = None

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()

        data["key"] = self.key.value

        if self.additional_period is not None:
            data["additional_period"] = self.additional_period.total_seconds()

        return data

    @classmethod
    def load(cls, **kwargs) -> "DataDeletionPeriod":
        kwargs["key"] = DataDeletionKey(kwargs["key"])
        if kwargs["additional_period"] is not None:
            kwargs["additional_period"] = timedelta(seconds=kwargs["additional_period"])
        return DataDeletionPeriod(**kwargs)

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = DataDeletionPeriod._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "state_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "key", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "additional_period",
                    EndpointDocumentationPropertyType.NUMBER,
                ),
            ]
        )
        return base
