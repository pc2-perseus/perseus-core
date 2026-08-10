from dataclasses import dataclass, field
from typing import Any, Self

from bson import ObjectId

from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)


@dataclass(kw_only=True)
class DatabaseItem:
    """
    Base class of all classes that have entities inside the database.

    :param _id: Unique identifier of the database entry according to MongoDB specification
    :type _id: ObjectId | None
    :param files: List of file identifiers and ids associated with this object
    :type files: dict[str | ObjectId]
    :param file_tags: Mapping of file identifiers to given tags
    :type file_tags: dict[str | list[str]]
    """

    _id: ObjectId | None = None
    files: dict[str, ObjectId] = field(default_factory=dict)
    file_tags: dict[str, list[str]] = field(default_factory=dict)

    @property
    def db_id(self) -> ObjectId | None:
        """
        Returns the id of the database entry associated with this object.

        :return: The database id
        :rtype: ObjectId | None
        """
        return self._id

    def db_repr(self) -> dict[str, Any]:
        """
        Returns a dictionary representation of the object that can be stored inside a MongoDB database.
        Has to be overridden by subclasses if they hold non-builtin data types.

        :return: A dictionary representation of the object
        :rtype: dict[str, Any]
        """
        return self.__dict__

    def json_repr(self) -> dict[str, Any]:
        """
        Returns a dictionary representation of the object that can be used when sending data to the frontend.

        :return: A dictionary representation of the object
        :rtype: dict[str, Any]
        """
        json_dict = self.db_repr()
        json_dict["_id"] = str(json_dict["_id"])
        for k in json_dict["files"]:
            json_dict["files"][k] = str(json_dict["files"][k])
        return json_dict

    # SIGNALS

    def emit_events_creation(self):
        """
        Emits a creation event related to a database item.

        This method sends a signal indicating that a database item creation event
        has occurred.
        """
        from perseus.utils.signals.create_and_send_signal import (  # noqa: PLC0415
            DatabaseItemEventType,
            send_database_item_signal,
        )  # lazy import to avoid circular imports

        send_database_item_signal(self, DatabaseItemEventType.CREATE)

    def emit_events_update(self, old: Self):
        """
        Emit an event signaling that a database item has been updated.

        This method is responsible for notifying listeners about the update
        of a database item by emitting a signal. An additional payload with
        information about the old item state is included in the signal.

        Parameters:
        old (Self): The previous state of the database item to be included
                    in the event payload. Must be the same type as the current.
        """
        from perseus.utils.signals.create_and_send_signal import (  # noqa: PLC0415
            DatabaseItemEventType,
            send_database_item_signal,
        )  # lazy import to avoid circular imports

        send_database_item_signal(
            self, DatabaseItemEventType.UPDATE, additional_payload={"old": old}
        )

    def emit_events_deletion(self):
        """
        Emits a deletion event for a database item.

        This method triggers a signal to broadcast that a database item has been
        deleted.
        """
        from perseus.utils.signals.create_and_send_signal import (  # noqa: PLC0415
            DatabaseItemEventType,
            send_database_item_signal,
        )  # lazy import to avoid circular imports

        send_database_item_signal(self, DatabaseItemEventType.DELETE)

    @classmethod
    def load(cls, **kwargs):
        """
        Loads an object from a database entry.

        :param kwargs: The attributes stored in the database
        :return: The loaded object
        :rtype: cls
        """
        return cls(**kwargs)

    @classmethod
    def _basic_openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
        property_name: str | None = None,
    ) -> EndpointDocumentationProperty:
        name = cls.__name__.lower() if property_name is None else property_name
        if accept_null:
            base = EndpointDocumentationProperty(
                name,
                EndpointDocumentationPropertyType.OBJECT,
                EndpointDocumentationPropertyType.NULL,
                properties=[],
            )
        else:
            base = EndpointDocumentationProperty(
                name,
                EndpointDocumentationPropertyType.OBJECT,
                properties=[],
            )
        if include_id:
            base.properties.append(
                EndpointDocumentationProperty(
                    "_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                )
            )
        if include_files:
            base.properties.append(
                EndpointDocumentationProperty(
                    "files", EndpointDocumentationPropertyType.OBJECT
                )
            )
        if include_file_tags:
            base.properties.append(
                EndpointDocumentationProperty(
                    "file_tags", EndpointDocumentationPropertyType.OBJECT
                )
            )
        return base

    @classmethod
    def openapi_documentation_property(
        cls,
        include_id: bool = True,
        include_files: bool = False,
        include_file_tags: bool = False,
        accept_null: bool = False,
    ) -> EndpointDocumentationProperty:
        """
        Returns a class representation for the use within an OpenAPI specification.

        :param include_id: If the ObjectId should be included in the documentation
        :type include_id: bool
        :param include_files: If the files attribute should be included in the documentation
        :type include_files: bool
        :param include_file_tags: If the file tags attribute should be included in the documentation
        :type include_file_tags: bool
        :param accept_null: If the property can also be null
        :type accept_null: bool
        :return: The class representation for the use within an OpenAPI specification
        :rtype: EndpointDocumentationProperty
        """
        # pylint: disable=W0613
        return DatabaseItem._basic_openapi_documentation_property()
