from bson import ObjectId

from perseus.datamanager import Project

from .base import ImageProvider

PUBLIC_IMAGE_TAG = "public-information-image"


class DatabaseImageProvider(ImageProvider):
    def get_main_file_id(self, project: Project) -> ObjectId | None:
        file_id = self._tagged_image_file_id(
            project.public_information.files,
            project.public_information.file_tags,
        )
        if file_id is not None:
            return file_id

        file_id = self._first_file_id(project.public_information.files)
        if file_id is not None:
            return file_id

        return self._tagged_image_file_id(project.files, project.file_tags)

    def _tagged_image_file_id(
        self, files: dict[str, ObjectId], file_tags: dict[str, list[str]]
    ) -> ObjectId | None:
        for identifier, tags in file_tags.items():
            if PUBLIC_IMAGE_TAG in tags and identifier in files:
                return files[identifier]

        return None

    def _first_file_id(self, files: dict[str, ObjectId]) -> ObjectId | None:
        if not files:
            return None

        return next(iter(files.values()))
