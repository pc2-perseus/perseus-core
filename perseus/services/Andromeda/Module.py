from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError

from perseus.datamanager import AndromedaConfiguration, DatabaseManager
from perseus.model.andromeda.configuration import ProfileConfiguration

from ..BaseService import BaseService


class Module(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/module"

    _INTERNAL_REQUEST_KEYS = {"fastapi_request", "fastapi_session"}

    @classmethod
    def initialize(cls):
        return

    @classmethod
    def _get_config(cls, db_manager: DatabaseManager) -> AndromedaConfiguration:
        config = db_manager.get_item(AndromedaConfiguration)
        if config is None:
            raise HTTPException(status_code=404, detail="Config not found")
        return config

    @classmethod
    def _extract_request_body(cls, **kwargs) -> dict[str, Any]:
        fastapi_request = kwargs.get("fastapi_request")
        request_json = getattr(fastapi_request, "_json", None)
        if isinstance(request_json, dict):
            return request_json

        return {
            key: value
            for key, value in kwargs.items()
            if key not in cls._INTERNAL_REQUEST_KEYS
        }

    @classmethod
    def _split_path(cls, path: str) -> list[str]:
        if not path or path.startswith("/") or path.endswith("/") or "//" in path:
            raise HTTPException(status_code=404, detail="Not found")
        return path.split("/")

    @classmethod
    def handle_post(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if headers is not None and "perseus-person-oid" in headers:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()
        path_parts = cls._split_path(path)

        if len(path_parts) == 1:
            module_name = path_parts[0]
            config = cls._get_config(db_manager=db_manager)

            if module_name not in config.enabled_modules:
                config.enabled_modules.append(module_name)
            if module_name not in config.module_configurations:
                config.module_configurations[module_name] = (
                    ProfileConfiguration().model_dump()
                    if module_name == "profile"
                    else {}
                )

            return {"result": db_manager.add_item(config) is not None}

        if len(path_parts) == 2 and path_parts[1] == "config":
            module_name = path_parts[0]
            config = cls._get_config(db_manager=db_manager)
            module_configuration = cls._extract_request_body(**kwargs)
            if module_name == "profile":
                try:
                    module_configuration = ProfileConfiguration.model_validate(
                        module_configuration
                    ).model_dump()
                except ValidationError as error:
                    raise HTTPException(
                        status_code=400, detail="Invalid profile configuration"
                    ) from error
            config.module_configurations[module_name] = module_configuration
            return {"result": db_manager.add_item(config) is not None}

        raise HTTPException(status_code=404, detail="Not found")

    @classmethod
    def handle_delete(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:
        if headers is not None and "perseus-person-oid" in headers:
            raise HTTPException(status_code=403, detail="Forbidden")

        path_parts = cls._split_path(path)

        if len(path_parts) == 1:
            db_manager = DatabaseManager()

            config = cls._get_config(db_manager=db_manager)
            module_name = path_parts[0]

            config.enabled_modules = [
                enabled_module
                for enabled_module in config.enabled_modules
                if enabled_module != module_name
            ]
            return {"result": db_manager.add_item(config) is not None}

        raise HTTPException(status_code=404, detail="Not found")
