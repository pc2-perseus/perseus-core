import importlib
import os
import shutil
import subprocess
import typing
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from typing import IO, TypedDict, TypeVar, get_args, get_origin
from urllib.parse import urlsplit

import gridfs
import pymongo
from bson import BSON, ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient, ReplaceOne, database
from pymongo.errors import (
    BulkWriteError,
    ConnectionFailure,
    DuplicateKeyError,
    ExecutionTimeout,
    PyMongoError,
)

from perseus.config import (
    BACKUP_PATH,
    MONGODB_DATABASE_GRID_FS_NAME,
    MONGODB_DATABASE_NAME,
    MONGODB_URI,
)
from perseus.logger import development_logger, production_logger

from .DatabaseItem import DatabaseItem
from .kwargs_by_dataclass import kwargs_by_dataclass

S = TypeVar("S")
T = TypeVar("T")
U = TypeVar("U")


@dataclass
class IndexDefinition:
    field: str
    unique: bool  # see https://www.mongodb.com/docs/manual/core/index-unique/
    index: bool  # https://www.mongodb.com/docs/manual/core/indexes/index-types/index-single/
    text_index: (
        bool  # https://www.mongodb.com/docs/manual/core/indexes/index-types/index-text/
    )
    sparse: bool  # see https://www.mongodb.com/docs/manual/core/index-sparse/


def server_uri(uri: str) -> str:
    """
    Removes the database from a MongoDB connection string.

    mongodump only dumps the database that is part of the connection string,
    which would silently leave the PERSEUS files out of the backup.

    :param uri: The MongoDB connection string
    :type uri: str
    :return: The connection string without a database
    :rtype: str
    """
    parts = urlsplit(uri)
    db_name = parts.path.lstrip("/")
    if not db_name:
        return uri

    query = parts.query
    if parts.username and "authsource" not in query.lower():
        # the database is also the authentication database, so keep it as one
        query = f"{query}&authSource={db_name}" if query else f"authSource={db_name}"

    options = f"?{query}" if query else ""
    return f"{parts.scheme}://{parts.netloc}/{options}"


class DatabaseManager:
    """
    The database manager handles all request to the MongoDB instance connected to PERSEUS.
    It also creates all necessary connections between files and entities.
    The connected MongoDB instance is specified in the config of PERSEUS.
    """

    _client: MongoClient
    _db: database
    _files: gridfs.GridFS
    _indexes_ensured: set[type]

    def __init__(self):
        self._client = MongoClient(MONGODB_URI, tz_aware=True)
        self._db = self._client[MONGODB_DATABASE_NAME]
        self._files = gridfs.GridFS(self._client[MONGODB_DATABASE_GRID_FS_NAME])
        self._indexes_ensured: set[type] = set()

    def __get_items(
        self,
        class_name: str,
        search_filter: dict | None = None,
        module_name: str | None = None,
        sort_by: dict[str, int] | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list | None:
        if search_filter is None:
            search_filter = {}
        try:
            cursor = self._db[class_name].find(search_filter)
            if sort_by is not None:
                cursor.sort([(k, sort_by[k]) for k in sort_by])
            if page is not None and size is not None:
                cursor.skip((page - 1) * size)
            if size is not None:
                cursor.limit(size)
            db_items: list[dict] = list(cursor)
            if module_name is not None:
                module = importlib.import_module(module_name)
                cls = getattr(module, class_name)
            else:
                cls = globals()[class_name]
            return [
                cls.load(**kwargs_by_dataclass(cls, **db_item)) for db_item in db_items
            ]
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to fetch an object from type %s. "
                + "It will try to reconnect on the next query.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to fetch items because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to fetch items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        except KeyError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS could not fetch the class named %s. "
                + "Please check the development logs for more detail.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except TypeError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS could not initialize objects of type %s. "
                + "Please check the development logs for more detail.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover

    def __get_item(
        self,
        class_name: str,
        search_filter: dict | None = None,
        module_name: str | None = None,
    ):
        if search_filter is None:
            search_filter = {}
        try:
            db_item = self._db[class_name].find_one(search_filter)
            if db_item is None:
                return None
            if module_name is not None:
                module = importlib.import_module(module_name)
                cls = getattr(module, class_name)
            else:
                cls = globals()[class_name]
            return cls.load(**kwargs_by_dataclass(cls, **db_item))
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to fetch an object from type %s. "
                + "It will try to reconnect on the next query.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to fetch an item because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to fetch an item. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        except KeyError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS could not fetch the class named %s. "
                + "Please check the development logs for more detail.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except TypeError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS could not initialize an object of type %s. "
                + "Please check the development logs for more detail.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover

    def __add_file(self, file: IO) -> ObjectId | None:
        try:
            return self._files.put(file.read(), filename=os.path.basename(file.name))
        except gridfs.errors.FileExists as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not add a file because it already existed in the database. "
                + "If you want to update a file, please delete the old version first."
            )
            development_logger.critical(exception, exc_info=True)
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to add a file. "
                + "It will try to reconnect on the next query."
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to add a file because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to add a file. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover

    def __get_index_definitions(
        self, cls: type[DatabaseItem], prefix: str = ""
    ) -> list[IndexDefinition]:
        indexes: list[IndexDefinition] = []
        hints = typing.get_type_hints(cls)

        for f in fields(cls):
            hint = hints[f.name]

            # Recurse into list[DatabaseItem] fields (embedded documents)
            if get_origin(hint) is list:
                args = get_args(hint)
                if (
                    args
                    and isinstance(args[0], type)
                    and issubclass(args[0], DatabaseItem)
                ):
                    indexes.extend(
                        self.__get_index_definitions(
                            args[0], prefix=f"{prefix}{f.name}."
                        )
                    )
                    continue

            # Recurse into embedded DatabaseItem fields
            if isinstance(hint, type) and issubclass(hint, DatabaseItem):
                indexes.extend(
                    self.__get_index_definitions(hint, prefix=f"{prefix}{f.name}.")
                )
                continue

            db_metadata = f.metadata.get("db")
            if not db_metadata:
                continue

            unique = db_metadata.get("unique", False)
            index = db_metadata.get("index", False)
            text_index = db_metadata.get("text_index", False)
            sparse = db_metadata.get("sparse", False)

            # unique and sparse both imply index
            if unique or sparse:
                index = True

            if unique or index or text_index or sparse:
                indexes.append(
                    IndexDefinition(
                        field=f"{prefix}{f.name}",
                        unique=unique,
                        index=index,
                        text_index=text_index,
                        sparse=sparse,
                    )
                )

        return indexes

    @staticmethod
    def __document_without_id(item: DatabaseItem) -> dict:
        # remove potential _id field from database item so MongoDB will set it automatically
        document = item.db_repr().copy()
        document.pop("_id", None)
        return document

    @staticmethod
    def __validated_object_ids(
        cls: type[DatabaseItem], items: list[DatabaseItem]
    ) -> list[ObjectId]:
        object_ids: list[ObjectId] = []
        for item in items:
            if type(item) is not cls:
                raise TypeError(f"The item {item} is not a {cls}")
            if item.db_id is None:
                raise ValueError(f"The item {item} has no database ID")
            object_ids.append(ObjectId(str(item.db_id)))
        return object_ids

    @staticmethod
    def __normalize_tags(tags: str | list[str] | None) -> list[str]:
        if tags is None:
            return []
        if isinstance(tags, str):
            return [tags]
        return list(tags)

    def add_item(self, item: DatabaseItem) -> ObjectId | None:
        """
        Adds a new item to the database or updates an existing one.

        :param item: The item to add or update
        :type item: DatabaseItem
        :return: The given ObjectId or None if error occurred
        :rtype: ObjectId | None
        """
        # pylint: disable=W0212
        object_id: ObjectId | None = item.db_id
        object_dict = self.__document_without_id(item)

        self.ensure_indexes(type(item))

        try:
            collection = self._db[type(item).__name__]
            if object_id is not None:
                search_filter = {"_id": ObjectId(str(object_id))}
                old_db_item = collection.find_one(search_filter)
                if old_db_item is not None:  # if entry already exists in database
                    old_item = None
                    try:
                        old_item = type(item).load(
                            **kwargs_by_dataclass(type(item), **old_db_item)
                        )
                    except TypeError as exception:
                        development_logger.error(exception, exc_info=True)

                    collection.replace_one(search_filter, object_dict)
                    if old_item is not None:
                        item.emit_events_update(old_item)
                    return object_id

            returned_id = collection.insert_one(object_dict).inserted_id
            item._id = returned_id
            item.emit_events_creation()
            return returned_id
        except DuplicateKeyError:
            raise  # let callers handle this specifically
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to insert an object. "
                + "It will try to reconnect on the next query."
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to add an item because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to add an item. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover

    def update_item_if(self, item: DatabaseItem, search_filter: dict) -> bool | None:
        """Replace an existing item only if its stored fields still match.

        The match and replacement are a single MongoDB operation, without an
        upsert. Return False for a stale/missing item, or None on database error.
        """
        if item.db_id is None:
            raise ValueError("The item has no database ID")
        self.ensure_indexes(type(item))
        query = {**search_filter, "_id": ObjectId(str(item.db_id))}
        try:
            old_document = self._db[type(item).__name__].find_one_and_replace(
                query, self.__document_without_id(item)
            )
            if old_document is None:
                return False
            old_item = type(item).load(
                **kwargs_by_dataclass(type(item), **old_document)
            )
            item.emit_events_update(old_item)
            return True
        except PyMongoError as exception:
            production_logger.error("Could not conditionally update database item")
            development_logger.error(exception, exc_info=True)
            return None

    def add_items(
        self, cls: type[DatabaseItem], items: list[DatabaseItem], ordered: bool = False
    ) -> list[ObjectId]:
        """
        Inserts multiple items of a specified class type into the database collection.
        Validates that each item matches the provided class type before attempting
        insertion. Handles database connection issues and timeouts by logging errors
        and returning an empty list, while propagating duplicate key errors.

        :param cls: The class type defining the schema for the items.
        :param items: A list of instances belonging to the specified class type.
        :param ordered: Indicates whether the documents should be inserted in order. See https://www.mongodb.com/docs/manual/reference/method/db.collection.bulkwrite/#parameters for more information.
        :return: Inserted object IDs in the same order as ``items``, or an empty
            list if a non-critical database error occurs.
        :raises TypeError: If any item in the list does not match the specified class
            type.
        """

        self.ensure_indexes(cls)

        collection = self._db[cls.__name__]

        if not items:
            return []

        for item in items:
            if type(item) is not cls:
                raise TypeError(f"The item {item} is not a {cls}")

        items_db_objects = [self.__document_without_id(item) for item in items]

        try:
            inserted_ids: list[ObjectId] = collection.insert_many(
                documents=items_db_objects, ordered=ordered
            ).inserted_ids

            # add ids to the objects and emit creation event
            for item, inserted_id in zip(items, inserted_ids, strict=True):
                item._id = inserted_id
                item.emit_events_creation()
            return inserted_ids
        except BulkWriteError as exception:
            # Some documents may have been inserted before the failure. Give those
            # items their IDs and emit their events so they are not left in limbo.
            failed_indices = {
                write_error["index"]
                for write_error in exception.details.get("writeErrors", [])
            }
            if ordered:
                inserted_indices = set(range(exception.details.get("nInserted", 0)))
            else:
                inserted_indices = set(range(len(items))) - failed_indices
            for index in sorted(inserted_indices):
                items[index]._id = items_db_objects[index]["_id"]
                items[index].emit_events_creation()
            raise  # let callers handle this specifically
        except DuplicateKeyError:
            raise  # let callers handle this specifically
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to insert many objects. "
                + "It will try to reconnect on the next query."
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to add an item because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to add many items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)

        return []

    def update_items(
        self,
        cls: type[DatabaseItem],
        items: list[DatabaseItem],
        ordered: bool = True,
    ) -> list[ObjectId]:
        """
        Replaces multiple existing items and emits their update events.

        :param cls: The class type defining the schema for the items.
        :param items: Existing instances of ``cls`` to replace.
        :param ordered: Indicates whether the replacements should be applied in order and stop at the first failure. See https://www.mongodb.com/docs/manual/reference/method/db.collection.bulkwrite/#parameters for more information.
        :return: Updated object IDs in the same order as ``items``, or an empty
            list if a non-critical database error occurs.
        :raises TypeError: If an item does not match ``cls``.
        :raises ValueError: If an item has no ID or no matching database document.
        """
        self.ensure_indexes(cls)

        collection = self._db[cls.__name__]

        if not items:
            return []

        object_ids = self.__validated_object_ids(cls, items)
        replacement_documents = [self.__document_without_id(item) for item in items]

        try:
            # Update events include the old item. Fetch it before replacing documents,
            # since MongoDB's bulk-write result does not return previous versions.
            old_items_by_id = {
                db_item["_id"]: cls.load(**kwargs_by_dataclass(cls, **db_item))
                for db_item in collection.find({"_id": {"$in": object_ids}})
            }
            missing_ids = set(object_ids) - old_items_by_id.keys()
            if missing_ids:
                raise ValueError(f"Items do not exist in the database: {missing_ids}")

            # update_many cannot be used here: it applies one update expression to
            # every match, whereas each item has its own replacement document.
            collection.bulk_write(
                [
                    ReplaceOne({"_id": object_id}, replacement_document)
                    for object_id, replacement_document in zip(
                        object_ids, replacement_documents, strict=True
                    )
                ],
                ordered=ordered,
            )
            # Keep event order aligned with the caller's items and returned IDs.
            for item, object_id in zip(items, object_ids, strict=True):
                item.emit_events_update(old_items_by_id[object_id])
            return object_ids
        except BulkWriteError as exception:
            # Some documents may have been replaced before the failure. Emit their
            # events so listeners do not miss those updates.
            write_errors = exception.details.get("writeErrors", [])
            if write_errors:
                failed_indices = {write_error["index"] for write_error in write_errors}
                if ordered:
                    updated_indices = range(min(failed_indices))
                else:
                    updated_indices = [
                        index
                        for index in range(len(items))
                        if index not in failed_indices
                    ]
                for index in updated_indices:
                    items[index].emit_events_update(old_items_by_id[object_ids[index]])
            raise  # let callers handle this specifically
        except DuplicateKeyError:
            raise  # let callers handle this specifically
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to update many items. "
                + "It will try to reconnect on the next query."
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to update items because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to update many items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)

        return []

    def get_items(
        self,
        cls: type[T],
        search_filter: dict | None = None,
        sort_by: dict[str, int] | None = None,
        page: int | None = None,
        size: int | None = None,
    ) -> list[T] | None:
        """
        Fetches a list of all instances for a certain class from the database.

        :param cls: The class to fetch instances for
        :type cls: type[T]
        :param search_filter: A mongodb search filter
        :type search_filter: dict | None
        :param sort_by: A mongodb sort dictionary
        :type sort_by: dict[str, int] | None
        :param page: Which page to return
        :type page: int | None
        :param size: Size of the (page) limit
        :type size: int | None
        :return: A list of all instances or None if an error occurred
        :rtype: list[T] | None
        """

        self.ensure_indexes(cls)

        return self.__get_items(
            cls.__name__,
            search_filter=search_filter,
            module_name=cls.__module__,
            sort_by=sort_by,
            page=page,
            size=size,
        )

    def get_item(
        self,
        cls: type[S],
        oid: str | ObjectId | None = None,
        search_filter: dict | None = None,
    ) -> S | None:
        """
        Fetches the first instance for a certain class from the database.

        :param cls: The class to fetch the instance for
        :type cls: type[T]
        :param oid: The ObjectId of the object to fetch as string
        :type oid: str | ObjectId | None
        :param search_filter: A mongodb search filter
        :type search_filter: dict | None
        :return: The instance or None if an error occurred
        :rtype: S | None
        """

        self.ensure_indexes(cls)

        if oid is not None:
            if search_filter is None:
                search_filter = {}
            if isinstance(oid, ObjectId):
                search_filter["_id"] = oid
            if isinstance(oid, str):
                try:
                    search_filter["_id"] = ObjectId(oid)
                except InvalidId:
                    return None
        return self.__get_item(cls.__name__, search_filter, module_name=cls.__module__)

    def update_fields(
        self, cls: type[DatabaseItem], search_filter: dict, values: dict
    ) -> int | None:
        """
        Sets fields of all documents of a class that match the search filter, without
        replacing the documents. Concurrent changes of other fields are kept. No update
        events are emitted, so it is meant for technical fields only.

        :param cls: The class whose collection is updated
        :type cls: type[DatabaseItem]
        :param search_filter: A mongodb search filter
        :type search_filter: dict
        :param values: The fields to set and their values
        :type values: dict
        :return: The number of modified documents or None if an error occurred
        :rtype: int | None
        """
        self.ensure_indexes(cls)
        try:
            return (
                self._db[cls.__name__]
                .update_many(search_filter, {"$set": values})
                .modified_count
            )
        except PyMongoError as exception:
            production_logger.error(
                "PERSEUS could not update fields of items of type %s.", cls.__name__
            )
            development_logger.error(exception, exc_info=True)
            return None

    def count_items(
        self, cls: type[T], search_filter: dict | None = None
    ) -> int | None:
        """
        Counts the number of documents of a specified class type in the database.

        It performs the operation on the collection corresponding to the class type
        and applies the provided search filter, if any. In case of database connection issues,
        timeouts, or other unexpected errors, it logs the error details and returns None.

        Parameters:
            cls (type[T]): The class type whose corresponding collection should be queried.
            search_filter (dict | None): A dictionary defining the filtering criteria for counting
                documents. Defaults to None, which applies no filter.

        Returns:
            int | None: The count of documents matching the criteria. Returns None if an error
                occurs during query execution.
        """
        try:
            self.ensure_indexes(cls)
            result = self._db[cls.__name__].count_documents(search_filter or {})
            return result
        except ConnectionFailure as exception:
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to count items of type %s. "
                + "It will try to reconnect on the next query.",
                cls.__name__,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:
            production_logger.error(
                "PERSEUS could not finish to count items because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to count items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        return None

    def delete_item(self, item: DatabaseItem) -> bool | None:
        """
        Removes an item from the database.

        :param item: The item to remove
        :type item: DatabaseItem
        :return: If the deletion was successful or None if error occurred
        :rtype: bool | None
        """
        class_name = type(item).__name__
        try:
            result = self._db[class_name].delete_one({"_id": ObjectId(str(item.db_id))})
            are_items_deleted = result.deleted_count > 0

            if are_items_deleted:
                item.emit_events_deletion()

            return are_items_deleted
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to delete an object from type %s. "
                + "It will try to reconnect on the next query.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to delete items because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to delete items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover

    def delete_items(
        self, cls: type[DatabaseItem], items: list[DatabaseItem]
    ) -> bool | None:
        """
        Removes multiple items from the database and emits deletion events.

        :param cls: The class type defining the schema for the items.
        :param items: Existing instances of ``cls`` to remove.
        :return: Whether at least one item was deleted, or ``None`` if an error
            occurred or no items were supplied.
        :raises TypeError: If an item does not match ``cls``.
        :raises ValueError: If an item has no database ID.
        """
        self.ensure_indexes(cls)

        collection = self._db[cls.__name__]

        if not items:
            return None

        object_ids = self.__validated_object_ids(cls, items)

        try:
            # delete_many only returns a count. Find matching IDs first so an
            # event is emitted only for items that are actually deleted.
            existing_ids = {
                db_item["_id"]
                for db_item in collection.find({"_id": {"$in": object_ids}}, {"_id": 1})
            }
            result = collection.delete_many({"_id": {"$in": object_ids}})
            are_items_deleted = result.deleted_count > 0

            if are_items_deleted:
                # An item passed more than once is deleted once, so it also gets
                # only one event.
                emitted_ids: set[ObjectId] = set()
                for item, object_id in zip(items, object_ids, strict=True):
                    if object_id in existing_ids and object_id not in emitted_ids:
                        emitted_ids.add(object_id)
                        item.emit_events_deletion()

            return are_items_deleted
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to delete objects from type %s. "
                + "It will try to reconnect on the next query.",
                cls.__name__,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to delete items because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to delete items. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)

        return None  # pragma: no cover

    def get_distinct_values(
        self, cls: type[S], attribute: str, attribute_type: type[U], allow_none=True
    ) -> list[U]:
        """
        Returns a list of all distinct values for an attribute of a certain class.

        :param cls: The class to search for
        :param attribute: The attribute to search for
        :param attribute_type: The type of the attribute
        :param allow_none: If the list should return None in case a class holds this value
        :return: Returns a list of all distinct values found
        :rtype: list[Any]
        """
        class_name = cls.__name__
        try:
            values = self._db[class_name].aggregate(
                [
                    {"$match": {attribute: ({"$exists": True})}},
                    {"$group": {"_id": f"${attribute}"}},
                ]
            )
            if values is None:
                return []
            return [
                item["_id"]
                for item in list(values)
                if allow_none or item["_id"] is not None
            ]
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to fetch an object from type %s. "
                + "It will try to reconnect on the next query.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to fetch an item because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to fetch an item. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        except KeyError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS could not fetch the class named %s. "
                + "Please check the development logs for more detail.",
                class_name,
            )
            development_logger.critical(exception, exc_info=True)
        return []  # pragma: no cover

    def add_associated_file(
        self,
        item: DatabaseItem,
        file: IO,
        identifier: str | None = None,
        tags: str | list[str] | None = None,
    ) -> ObjectId | None:
        """
        Add a file to the database and connect it to a database item.
        This function also adds / updates the given database item.

        :param item: The database item with which the file is associated
        :type item: DatabaseItem
        :param file: A file-like python object that has been opened in binary mode
        :type file: IO
        :param identifier: An identifier for referencing to the uploaded file (becomes the filename if None is given)
        :type identifier: str | None
        :param tags: One or more tags associated with the file
        :type tags: str | list[str] | None
        :return: The object id of the uploaded file
        :rtype: ObjectId
        """
        if identifier is None:
            identifier = os.path.basename(file.name)
        if identifier in item.files and self._files.exists(item.files[identifier]):
            self._files.delete(item.files[identifier])
        file_oid = self.__add_file(file)
        item.files[identifier] = file_oid
        item.file_tags[identifier] = self.__normalize_tags(tags)
        self.add_item(item)
        if file_oid is None:  # pragma: no cover
            return None
        return file_oid

    @dataclass
    class FileAssociation:
        """Describes one file and the database item it should be associated with."""

        item: DatabaseItem
        file: IO
        identifier: str | None = None
        tags: str | list[str] | None = None

    def add_associated_files(
        self,
        cls: type[DatabaseItem],
        file_associations: list["DatabaseManager.FileAssociation"],
    ) -> list[ObjectId] | None:
        """
        Add files to the database and associate each one with its matching item.

        The changed items are persisted in a single bulk update.

        :param cls: The class type of every associated item.
        :param file_associations: Per-file item, file, identifier, and tag data.
        :return: Uploaded file IDs in association order, an empty list for no
            associations, or ``None`` if an upload fails.
        :raises TypeError: If items do not all have the same concrete type.
        :raises ValueError: If an item is not persisted or an item/identifier
            pair is duplicated.
        """
        if not file_associations:
            return []

        # Validate the complete request before writing to GridFS.  This avoids
        # leaving uploaded files behind for an invalid association later on.
        items = [file_association.item for file_association in file_associations]
        object_ids = self.__validated_object_ids(cls, items)

        resolved_identifiers: list[str] = []
        associations: set[tuple[ObjectId, str]] = set()
        for file_association, object_id in zip(
            file_associations, object_ids, strict=True
        ):
            resolved_identifier = (
                os.path.basename(file_association.file.name)
                if file_association.identifier is None
                else file_association.identifier
            )
            association = (object_id, resolved_identifier)
            if association in associations:
                raise ValueError(
                    "Each item can only have one file per identifier in a bulk upload"
                )
            associations.add(association)
            resolved_identifiers.append(resolved_identifier)

        # Upload first and retain the IDs in input order, which is also the
        # order promised by this method's return value.  If an upload fails,
        # remove every file uploaded by this call before returning.
        file_ids: list[ObjectId] = []
        for file_association in file_associations:
            file_id = self.__add_file(file_association.file)
            if file_id is None:  # pragma: no cover
                for uploaded_file_id in file_ids:
                    self._files.delete(uploaded_file_id)
                return None
            file_ids.append(file_id)

        # Update the in-memory items only after all uploads succeeded.  The
        # subsequent bulk update persists every association in one operation.
        old_file_ids: list[ObjectId | None] = []
        old_file_tags: list[list[str]] = []
        for item, identifier, file_association, file_id in zip(
            items, resolved_identifiers, file_associations, file_ids, strict=True
        ):
            old_file_ids.append(item.files.get(identifier))
            old_file_tags.append(list(item.file_tags.get(identifier, [])))
            item.files[identifier] = file_id
            item.file_tags[identifier] = self.__normalize_tags(file_association.tags)

        def roll_back() -> None:
            # Restore the in-memory items, drop the new uploads and keep the old
            # files, which are still referenced.
            for item, identifier, old_file_id, old_tags in zip(
                items, resolved_identifiers, old_file_ids, old_file_tags, strict=True
            ):
                if old_file_id is None:
                    item.files.pop(identifier, None)
                    item.file_tags.pop(identifier, None)
                else:
                    item.files[identifier] = old_file_id
                    item.file_tags[identifier] = old_tags
            for uploaded_file_id in file_ids:
                self._files.delete(uploaded_file_id)

        # An item with several new files is persisted, and announced, only once.
        unique_items = list(
            {
                object_id: item
                for item, object_id in zip(items, object_ids, strict=True)
            }.values()
        )

        try:
            is_updated = bool(self.update_items(cls, unique_items))
        except Exception:
            roll_back()
            raise

        if not is_updated:  # pragma: no cover
            roll_back()
            return None

        # Delete superseded files only after their replacements are persisted.
        for old_file_id in old_file_ids:
            if old_file_id is not None and self._files.exists(old_file_id):
                self._files.delete(old_file_id)

        return file_ids

    def get_file(self, file_id: ObjectId) -> gridfs.GridOut:
        """
        Retrieves a certain file from the database.

        :param file_id: The object id of the file
        :type file_id: ObjectId
        :return: A file-like object in binary mode
        :rtype: gridfs.GridOut
        """
        return self._files.get(file_id)

    def ensure_indexes(self, cls: type[DatabaseItem]):
        # an index must only be ensured once per class/collection, so we keep track of which ones have been ensured
        if cls in self._indexes_ensured:
            return

        collection = self._db[cls.__name__]

        text_index_fields = []

        for index in self.__get_index_definitions(cls):
            if index.index:
                try:
                    collection.create_index(
                        [(index.field, 1)],
                        unique=index.unique,
                        sparse=index.sparse,
                        background=True,
                    )
                except pymongo.errors.OperationFailure as e:
                    # Handle index already exists with different options
                    if index.unique:
                        raise  # A missing uniqueness guarantee must never be ignored.
                    if "already exists with different options" in str(e):
                        production_logger.warning(
                            f"Index on {cls.__name__}.{index.field} exists with different options: {e}"
                        )
                    else:
                        raise
                except pymongo.errors.PyMongoError as e:
                    production_logger.error(
                        f"Failed to create index on {cls.__name__}.{index.field}: {e}"
                    )
                    raise
            if index.text_index:
                text_index_fields.append((index.field, "text"))

        if text_index_fields:
            try:
                collection.create_index(
                    text_index_fields,
                    name=f"{cls.__name__}_text_search",
                    background=True,
                )
            except pymongo.errors.OperationFailure as e:
                # Handle index already exists with different options
                if "already exists with different options" in str(e):
                    production_logger.warning(
                        f"Text index on {cls.__name__} exists with different options: {e}"
                    )
                else:
                    raise
            except pymongo.errors.PyMongoError as e:
                production_logger.error(
                    f"Failed to create text index on {cls.__name__}: {e}"
                )
                raise

        # compound indexes, defined by a class as COMPOUND_INDEXES: a list of dicts
        # with "keys" (list of (field, direction)) and further create_index options
        for compound_index in getattr(cls, "COMPOUND_INDEXES", ()):
            options = {
                key: value for key, value in compound_index.items() if key != "keys"
            }
            try:
                collection.create_index(
                    compound_index["keys"], background=True, **options
                )
            except pymongo.errors.OperationFailure as e:
                if options.get("unique"):
                    raise  # A missing uniqueness guarantee must never be ignored.
                # 85/86: an index with the same keys exists with another name or options
                if e.code in (85, 86):
                    production_logger.warning(
                        f"Compound index on {cls.__name__} exists with different options: {e}"
                    )
                else:
                    raise
            except pymongo.errors.PyMongoError as e:
                production_logger.error(
                    f"Failed to create compound index on {cls.__name__}: {e}"
                )
                raise

        self._indexes_ensured.add(cls)

    def execute_backup(self) -> bool:
        """
        Produces a backup of the current state of the database.

        :return: If the backup has been created
        :rtype: bool
        """
        # pylint: disable=W0718
        backup_id = (
            datetime.now(tz=timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace(":", "_")
        )
        path = f"{BACKUP_PATH}/{backup_id}.archive.gz"
        # a dump that fails halfway would leave an archive that looks like a
        # backup, so it is written next to its place and only moved there once
        # mongodump is through
        unfinished_path = f"{path}.part"
        try:
            os.makedirs(BACKUP_PATH, exist_ok=True)
            # mongodump can only be limited to a single database, but PERSEUS
            # uses two - one for the documents and one for the files - so the
            # whole server is dumped and the restore picks them out again
            subprocess.run(
                [
                    "mongodump",
                    f"--uri={server_uri(MONGODB_URI)}",
                    f"--archive={unfinished_path}",
                    "--gzip",
                ],
                check=True,
                capture_output=True,
                text=True,
                errors="replace",
            )
            os.replace(unfinished_path, path)
            production_logger.info("Created backup %s at %s", backup_id, path)
            return True
        except Exception as e:
            production_logger.error("Could not finish backup")
            # a failed mongodump only says "non-zero exit status" - log its output
            production_logger.error(getattr(e, "stderr", None) or e, exc_info=True)
            self._discard_unfinished_backup(unfinished_path)
        return False

    @staticmethod
    def _discard_unfinished_backup(path: str):
        """
        Removes the archive of a backup that did not finish.

        :param path: The path of the unfinished archive
        :type path: str
        """
        # pylint: disable=W0718
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except Exception as e:
            production_logger.warning("Cannot delete unfinished backup '%s'", path)
            production_logger.warning(e, exc_info=True)

    def restore_from_backup(self, backup_id: str) -> bool:
        """
        Deletes the current database and restores it by using a backup.

        :param backup_id: The id (time code) of the backup to restore
        :type backup_id: str
        :return: If the database has been restored
        :rtype: bool
        """
        # pylint: disable=W0718
        path = f"{BACKUP_PATH}/{backup_id}.archive.gz"
        if not os.path.isfile(path):
            # backups that were created before the switch to mongodump
            return self._restore_from_tar_backup(backup_id)
        restore = [
            "mongorestore",
            f"--uri={server_uri(MONGODB_URI)}",
            f"--nsInclude={MONGODB_DATABASE_NAME}.*",
            f"--nsInclude={MONGODB_DATABASE_GRID_FS_NAME}.*",
            f"--archive={path}",
            "--gzip",
            # a restore that stops halfway leaves the database incomplete, but
            # at least it does so without hiding the reason in its output
            "--stopOnError",
        ]
        try:
            # read the archive once without writing anything - dropping the
            # databases for a backup that turns out to be unreadable would
            # destroy the only copy of the data that is left
            subprocess.run(
                restore + ["--dryRun"],
                check=True,
                capture_output=True,
                text=True,
                errors="replace",
            )
        except Exception as e:
            production_logger.error("Cannot read backup '%s' - nothing restored", path)
            production_logger.error(getattr(e, "stderr", None) or e, exc_info=True)
            return False

        try:
            self._client.drop_database(MONGODB_DATABASE_NAME)
            self._client.drop_database(MONGODB_DATABASE_GRID_FS_NAME)
            subprocess.run(
                restore,
                check=True,
                capture_output=True,
                text=True,
                errors="replace",
            )
            production_logger.info("Successfully restored from backup '%s'", path)
            return True
        except Exception as e:
            production_logger.critical(
                "Could not finish restoring from backup '%s'", path
            )
            production_logger.critical(getattr(e, "stderr", None) or e, exc_info=True)
        return False

    def _restore_from_tar_backup(self, backup_id: str) -> bool:
        """
        Restores the database from a backup in the legacy tar format.

        :param backup_id: The id (time code) of the backup to restore
        :type backup_id: str
        :return: If the database has been restored
        :rtype: bool
        """
        # pylint: disable=W0212,W0718
        try:
            path = f"{BACKUP_PATH}/{backup_id}"
            if not os.path.isfile(f"{path}.tar"):
                production_logger.warning(
                    "Cannot open backup - no file '%s.tar' found", backup_id
                )
                return False
            if os.path.exists(path):
                shutil.rmtree(path)
            os.mkdir(path)
            shutil.unpack_archive(f"{path}.tar", path)

            for collection in self._db.list_collections():
                self._db[collection["name"]].drop()
            for db_file in self._files.find():
                self._files.delete(db_file._id)

            for file in os.listdir(path):
                if file.endswith(".bson"):
                    with open(f"{path}/{file}", "rb") as f:
                        while True:
                            length_bytes = f.read(4)
                            if len(length_bytes) == 0:
                                break
                            doc = BSON(
                                length_bytes
                                + f.read(
                                    int.from_bytes(length_bytes, byteorder="little") - 4
                                )
                            ).decode()
                            self._db[file.split(".")[0]].insert_one(doc)

            files_path = f"{path}/files"
            if os.path.isdir(files_path):
                for file in os.listdir(files_path):
                    oid, filename = file.split("-", 1)
                    with open(f"{files_path}/{file}", "rb") as f:
                        self._files.put(
                            f.read(),
                            filename=os.path.basename(filename),
                            _id=ObjectId(oid),
                        )

            shutil.rmtree(path)

            production_logger.info(
                "Successfully restored from backup '%s.tar'", backup_id
            )
            return True
        except Exception as e:
            production_logger.critical(
                "Could not finish restoring from backup '%s.tar'", backup_id
            )
            production_logger.critical(e, exc_info=True)
            return False

    def delete_associated_file(
        self, item: DatabaseItem, identifier: str
    ) -> bool | None:
        """
        Deletes a file associated with a database item.
        This function also removes the file association and updates the given item.

        :param item: The database item with which the file is associated
        :type item: DatabaseItem
        :param identifier: The identifier used to reference the file
        :type identifier: str
        :return: True if the deletion was successful, False if the file does not
            exist, or None if an error occurred
        :rtype: bool | None
        """
        if identifier not in item.files:
            return False

        file_oid = item.files[identifier]

        try:
            if not self._files.exists(file_oid):
                return False

            self._files.delete(file_oid)
            del item.files[identifier]
            item.file_tags.pop(identifier, None)

            if self.add_item(item) is None:
                return None

            return True
        except ConnectionFailure as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS lost the connection to the database while trying to delete an associated file. "
                + "It will try to reconnect on the next query."
            )
            development_logger.critical(exception, exc_info=True)
        except ExecutionTimeout as exception:  # pragma: no cover
            production_logger.error(
                "PERSEUS could not finish to delete an associated file because of a database timeout."
            )
            development_logger.error(exception, exc_info=True)
        except PyMongoError as exception:  # pragma: no cover
            production_logger.critical(
                "PERSEUS faced an unknown database error while trying to delete an associated file. "
                + "Please check the development logs for more detail."
            )
            development_logger.critical(exception, exc_info=True)
        return None  # pragma: no cover
