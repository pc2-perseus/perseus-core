from io import IOBase
from typing import cast

from bson import ObjectId

from perseus.datamanager import DatabaseManager

from .base import FileManager


class DatabaseFileManager(FileManager):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def get_file(self, file_id: ObjectId) -> IOBase:
        return cast(IOBase, self.db_manager.get_file(file_id))
