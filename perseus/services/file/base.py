from abc import ABC, abstractmethod
from io import IOBase

from bson import ObjectId


class FileManager(ABC):
    @abstractmethod
    def get_file(self, file_id: ObjectId) -> IOBase:
        pass
