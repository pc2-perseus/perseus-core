from abc import ABC, abstractmethod

from bson import ObjectId

from perseus.datamanager import Project


class ImageProvider(ABC):
    @abstractmethod
    def get_main_file_id(self, project: Project) -> ObjectId | None:
        pass
