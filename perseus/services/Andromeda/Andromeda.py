from typing import Any

from fastapi import HTTPException

from perseus.datamanager import AndromedaConfiguration, DatabaseManager
from perseus.security import CoreRoleName

from ..BaseService import BaseService
from .ComputeProjects import ComputeProjects
from .ComputeProposals import ComputeProposals
from .Jobs import Jobs
from .Module import Module
from .Projects import Projects
from .Publications import Publications
from .SSHKey import SSHKeyService
from .Usage import Usage
from .User import User


class Andromeda(BaseService):
    @classmethod
    def initialize(cls):
        Andromeda.add_permission(CoreRoleName.OWNER)
        Andromeda.add_frontend_menu_item("Andromeda", "Andromeda")

        # Sub-services are not top-level members of perseus.services, so
        # initialize_services() never reaches them. Register their OpenAPI
        # documentation (and any other setup) here.
        for sub_service in (
            ComputeProjects,
            ComputeProposals,
            Jobs,
            Module,
            Projects,
            Publications,
            SSHKeyService,
            Usage,
            User,
        ):
            sub_service.initialize()

    @classmethod
    def handle_get(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if path == "config":
            db_manager = DatabaseManager()
            config = db_manager.get_item(AndromedaConfiguration)

            if config is None:
                raise HTTPException(status_code=404, detail="Config not found")

            return config.json_repr()

        if path == "compute-projects":
            return ComputeProjects.handle_get(path="", headers=headers, **kwargs)

        if path.startswith("compute-proposal/"):
            return ComputeProposals.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("projects/"):
            return Projects.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("user/"):
            return User.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path == "user":
            return User.handle_get(path="", headers=headers, **kwargs)

        if path.startswith("SSHKey/"):
            return SSHKeyService.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path == "SSHKey":
            return SSHKeyService.handle_get(path="", headers=headers, **kwargs)

        if path.startswith("Usage/"):
            return Usage.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("jobs/"):
            return Jobs.handle_get(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path == "publications":
            return Publications.handle_get(path="", headers=headers, **kwargs)

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_post(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if path.startswith("module/"):
            return Module.handle_post(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("compute-proposal/"):
            return ComputeProposals.handle_post(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("projects/"):
            return Projects.handle_post(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("user/"):
            return User.handle_post(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("SSHKey/"):
            return SSHKeyService.handle_post(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path == "SSHKey":
            return SSHKeyService.handle_post(path="", headers=headers, **kwargs)

        if path == "publications":
            return Publications.handle_post(path="", headers=headers, **kwargs)

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_delete(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if path.startswith("module/"):
            return Module.handle_delete(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("SSHKey/"):
            return SSHKeyService.handle_delete(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        if path.startswith("compute-proposal/"):
            return ComputeProposals.handle_delete(
                path=path.split("/", 1)[1], headers=headers, **kwargs
            )

        raise HTTPException(status_code=404, detail="Not found")
