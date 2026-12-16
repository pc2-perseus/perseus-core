from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)

from .Country import Country
from .DatabaseItem import DatabaseItem
from .Identity import Identity
from .Location import Location
from .kwargs_by_dataclass import kwargs_by_dataclass


@dataclass(kw_only=True)
class Person(DatabaseItem):
    """
    This class represents a Person.

    :param username: The username of the person which is used by the institution using PERSEUS
    :type username: str | None
    :param title: The title of the person
    :type title: str | None
    :param firstname: The first name of the person
    :type firstname: str
    :param lastname: The last name of the person
    :type lastname: str
    :param email: The email of the person
    :type email: str
    :param phone: The phone number of the person
    :type phone: str | None
    :param homepage: The homepage of the person
    :type homepage: str | None
    :param nationalities: The nationalities of the person
    :type nationalities: list[Country]
    :param location: The place of residence of the person
    :type location: Location | None
    :param affiliation_oid: The id of the affiliation the person belongs to
    :type affiliation_oid: str | None
    :param orcid: The ORCID-ID of the person
    :type orcid: str | None
    :param identities: The external identities of the person
    :type identities: list[Identity]
    :param custom_fields: The custom fields of the person
    :type custom_fields: dict[str, Any]
    """

    # pylint: disable=too-many-instance-attributes

    username: str | None = None
    title: str | None = None
    firstname: str
    lastname: str
    email: str
    phone: str | None = None
    homepage: str | None = None
    nationalities: list[Country]
    location: Location | None = None
    affiliation_oid: str | None = None
    orcid: str | None = None
    identities: list[Identity] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    custom_fields: dict[str, Any] = field(default_factory=dict)

    def full_name(self) -> str:
        """
        Returns the full name of the person, including title, firstname and lastname.

        :return: The full name
        :rtype: str
        """
        name = ""
        if self.title is not None:
            name = name + f"{self.title} "
        name = f"{name}{self.firstname} {self.lastname}"
        return name

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        if self.location is not None:
            data["location"] = self.location.db_repr()
        data["nationalities"] = [
            Country(nationality.value).name for nationality in self.nationalities
        ]
        if hasattr(self, "identities") and self.identities is not None:
            data["identities"] = [identity.db_repr() for identity in self.identities]
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "Person":
        kwargs["nationalities"] = [Country[data] for data in kwargs["nationalities"]]

        if "identities" in kwargs and kwargs["identities"] is not None:
            kwargs["identities"] = [
                Identity.load(**kwargs_by_dataclass(Identity, **identity))
                for identity in kwargs["identities"]
            ]

        if kwargs["location"] is not None:
            kwargs["location"] = Location.load(
                **kwargs_by_dataclass(Location, **kwargs["location"])
            )

        if "created_at" in kwargs:
            kwargs["created_at"] = datetime.fromisoformat(kwargs["created_at"])

        return Person(**kwargs)

    def get_best_matches(self, persons: list["Person"]) -> list["Person"]:
        """
        Finds the best matches among the given persons.

        :param persons: List of Person objects to compare against
        :type persons: list[Person]
        :return: The best matches
        :rtype: list[Person]
        """
        max_val = 70
        matches = []
        for person in persons:
            val = 100
            if (
                self.username is not None
                and person.username is not None
                and self.username != person.username
            ):
                val -= 5
            if self.title != person.title:
                val -= 10
            if self.firstname != person.firstname:
                val -= 25
            if self.lastname != person.lastname:
                val -= 25
            if self.email != person.email:
                val -= 5
            if (
                self.phone is not None
                and person.phone is not None
                and self.phone != person.phone
            ):
                val -= 5
            if (
                self.homepage is not None
                and person.homepage is not None
                and self.homepage != person.homepage
            ):
                val -= 5
            if self.nationalities != person.nationalities:
                val -= 25
            if (
                self.location is not None
                and person.location is not None
                and self.location.country != person.location.country
            ):
                val -= 5

            if val == max_val:
                matches.append(person)
            elif val > max_val:
                max_val = val
                matches = [person]
        return matches

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        base = Person._basic_openapi_documentation_property(
            include_id=include_id,
            include_files=include_files,
            include_file_tags=include_file_tags,
            accept_null=accept_null,
            property_name=property_name,
        )
        base.properties.extend(
            [
                EndpointDocumentationProperty(
                    "username",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "title",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "firstname",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "lastname",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "email",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "phone",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "homepage",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "nationalities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
                EndpointDocumentationProperty(
                    "identities",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Identity.openapi_documentation_property(
                        include_id=True,
                        include_files=True,
                        include_file_tags=True,
                    ),
                ),
                Location.openapi_documentation_property(accept_null=True),
                EndpointDocumentationProperty(
                    "orcid",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ]
        )
        return base
