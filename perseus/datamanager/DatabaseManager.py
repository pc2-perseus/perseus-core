import importlib
import os
import pathlib
import shutil
import typing
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from typing import IO, TypedDict, TypeVar, get_args, get_origin

import gridfs
import pymongo
from bson import BSON, ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient, database
from pymongo.errors import (
    ConnectionFailure,
    DuplicateKeyError,
    ExecutionTimeout,
    PyMongoError,
)

from perseus.config import (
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
    sparse: bool  # see https://www.mongodb.com/docs/manual/core/index-sparse/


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

            db_metadata = f.metadata.get("db")
            if not db_metadata:
                continue

            unique = db_metadata.get("unique", False)
            index = db_metadata.get("index", False)
            sparse = db_metadata.get("sparse", False)

            # unique and sparse both imply index
            if unique or sparse:
                index = True

            if unique or index or sparse:
                indexes.append(
                    IndexDefinition(
                        field=f"{prefix}{f.name}",
                        unique=unique,
                        index=index,
                        sparse=sparse,
                    )
                )

        return indexes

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
        object_dict: dict = item.db_repr().copy()
        del object_dict[
            "_id"
        ]  # remove potential _id field from database item so MongoDB will set it automatically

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
        if tags is None:
            item.file_tags[identifier] = []
        elif isinstance(tags, str):
            item.file_tags[identifier] = [tags]
        elif isinstance(tags, list):
            item.file_tags[identifier] = tags
        self.add_item(item)
        if file_oid is None:  # pragma: no cover
            return None
        return file_oid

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

        self._indexes_ensured.add(cls)

        self._indexes_ensured.add(cls)

    def execute_backup(self):
        """
        Produces a backup of the current state of the database.
        """
        # pylint: disable=W0212,W0718
        try:
            path = f"{pathlib.Path(__file__).parent.resolve()}/../backups/"
            dt = (
                datetime.now(tz=timezone.utc)
                .replace(microsecond=0)
                .isoformat()
                .replace(":", "_")
            )
            path += dt
            os.mkdir(path)
            for collection in self._db.list_collections():
                with open(f"{path}/{collection['name']}.bson", "wb") as f:
                    for document in self._db[collection["name"]].find():
                        f.write(BSON.encode(document))

            os.mkdir(path + "/files")
            for db_file in self._files.find():
                file = self.get_file(db_file._id)
                with open(
                    f"{path}/files/{str(db_file._id)}-{file.filename}", "wb"
                ) as f:
                    f.write(file.read())
            shutil.make_archive(path, "tar", path)
            shutil.rmtree(path)
            production_logger.info("Created backup %s at %s.tar", dt, path)
        except Exception as e:
            production_logger.error("Could not finish backup")
            production_logger.error(e, exc_info=True)

    def restore_from_backup(self, backup_id: str):
        """
        Deletes the current database and restores it by using a backup.

        :param backup_id: The id (time code) of the backup to restore
        :type backup_id: str
        """
        # pylint: disable=W0212,W0718
        try:
            path = f"{pathlib.Path(__file__).parent.resolve()}/../backups/{backup_id}"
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
