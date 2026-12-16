from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, ClassVar
import json
from fastapi import status, HTTPException

from blinker import signal

from perseus.datamanager import (
    DatabaseManager,
    FrontendMenuItem,
    FrontendMenuItemIcon,
    OpenapiDatabaseItem,
    OpenapiDatabaseItemMethod,
    Role,
    PersistentServiceStorage,
)

from perseus.documentation.EndpointDeprecationRegistry import (
    EndpointDeprecation,
    EndpointDeprecationRegistry,
)
from perseus.security import CoreRoleName
from perseus.documentation import EndpointDocumentation


EVENT_SIGNAL_NAME_ATTRIBUTE = "__perseus_event_signal_name__"


class BaseService(ABC):
    MAX_PAGE_SIZE = 100

    # Override for nested services so OpenAPI paths match real routes.
    # Example: "Andromeda/jobs" -> /service/Andromeda/jobs/...
    OPENAPI_SERVICE_PATH: ClassVar[str | None] = None

    @classmethod
    def on_event(cls, signal_name: str):
        """
        Registers a service method as a receiver for a named signal.

        Inside a service class body, use `@BaseService.on_event(...)`. The
        handler is registered automatically when the service subclass is created.
        """

        def decorator(method: classmethod | Callable[..., Any]):
            setattr(method, EVENT_SIGNAL_NAME_ATTRIBUTE, signal_name)
            return method

        return decorator

    def __init_subclass__(cls, **kwargs: Any):
        super().__init_subclass__(**kwargs)
        for method in cls.__dict__.values():
            signal_name = getattr(method, EVENT_SIGNAL_NAME_ATTRIBUTE, None)
            if signal_name is not None:
                cls.__connect_event_method(signal_name, method)

    @classmethod
    def __connect_event_method(
        cls, signal_name: str, method: classmethod | Callable[..., Any]
    ) -> None:
        receiver_method = cls.__bind_event_method(method)

        def handle_signal(sender: Any, payload: dict[str, Any] | None = None):
            event_payload = payload or {}
            event_object = event_payload.get("object", sender)
            event_kwargs = {
                key: value for key, value in event_payload.items() if key != "object"
            }
            return receiver_method(event_object, **event_kwargs)

        signal(signal_name).connect(handle_signal, weak=False)

    @classmethod
    def __bind_event_method(
        cls,
        method: classmethod | Callable[..., Any],
    ) -> Callable[..., Any]:
        # Convert classmethod descriptors to callables bound to the concrete
        # service class, so handlers receive the expected `cls`.
        if isinstance(method, classmethod):
            return method.__get__(None, cls)
        return method

    @classmethod
    @abstractmethod
    def initialize(cls):
        """
        Initializes the service.
        """

    @classmethod
    def add_permission(cls, role: CoreRoleName | str) -> bool:
        """
        Adds the permissions to use the service to a certain role.

        :param role: The role
        :type role: CoreRoleName | str
        :return: Whether the permission was successfully added or not
        """
        db_manager = DatabaseManager()
        role = db_manager.get_item(
            Role,
            search_filter={
                "name": role.value if isinstance(role, CoreRoleName) else role
            },
        )
        if role is None:
            return False
        role.add_permission("GET", f"/service/{cls.__name__}/*")
        role.add_permission("POST", f"/service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/service/{cls.__name__}/*")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def add_frontend_menu_item(
        cls, name: str, icon: FrontendMenuItemIcon | None = None
    ) -> bool:
        """
        Adds a frontend menu item for this service.

        :param name: The displayed name
        :type name: str
        :param icon: The icon to display
        :type icon: FrontendMenuItemIcon | None
        :return: Whether the item was successfully added or not
        """
        db_manager = DatabaseManager()
        items = db_manager.get_items(FrontendMenuItem)
        if items is None:
            return False
        if cls.__name__ not in [item.id for item in items]:
            new_item = FrontendMenuItem(
                id=cls.__name__, name=name, icon=icon, keyword="service"
            )
            new_item.add_required_permission("GET", f"/service/{cls.__name__}/*")
            new_item.add_required_permission("POST", f"/service/{cls.__name__}/*")
            new_item.add_required_permission("DELETE", f"/service/{cls.__name__}/*")
            oid = db_manager.add_item(new_item)
            return oid is not None
        return True

    @classmethod
    def _openapi_service_path(cls) -> str:
        """Service path segment(s) used in OpenAPI endpoint registration."""
        return cls.OPENAPI_SERVICE_PATH or cls.__name__

    @classmethod
    def _openapi_endpoint_path(cls, documentation: EndpointDocumentation) -> str:
        """Full OpenAPI path for a service endpoint, without a trailing slash."""
        service_path = cls._openapi_service_path()
        if documentation.endpoint:
            return f"/service/{service_path}/{documentation.endpoint}"
        return f"/service/{service_path}"

    @classmethod
    def __add_api_documentation(
        cls,
        http_method: OpenapiDatabaseItemMethod,
        documentation: EndpointDocumentation,
        description: str | None = None,
    ) -> bool:
        documentation.add_response(status.HTTP_404_NOT_FOUND, "Could not find service")
        specification = documentation.to_openapi()
        service_path = cls._openapi_service_path()
        # Group nested services (e.g. Andromeda/*) under the top-level service tag.
        tag_name = service_path.split("/", 1)[0]
        specification["tags"] = [f"Services - {tag_name}"]
        if description is not None:
            specification["description"] = description

        deprecation_description = documentation.get_deprecation_description()

        if deprecation_description is not None:
            if "description" in specification:
                specification["description"] += f"\n\n{deprecation_description}"
            else:
                specification["description"] = deprecation_description

        operation_service = service_path.replace("/", "_")
        specification["operationId"] = (
            f"service_{operation_service}_{http_method}_{documentation.endpoint}"
        )
        db_manager = DatabaseManager()
        oid = db_manager.add_item(
            OpenapiDatabaseItem(
                endpoint=cls._openapi_endpoint_path(documentation),
                http_method=http_method,
                openapi_specification=json.loads(json.dumps(specification)),
            )
        )

        if oid is not None and documentation.deprecated:
            EndpointDeprecationRegistry.register(
                EndpointDeprecation(
                    endpoint=cls._openapi_endpoint_path(documentation),
                    http_method=http_method,
                    deprecation_date=documentation.deprecated_date,
                    replacement=documentation.deprecated_replacement,
                    removal_version=documentation.deprecated_removal_version,
                    removal_date=documentation.deprecated_removal_date,
                    note=documentation.deprecated_note,
                )
            )

        return oid is not None

    @classmethod
    def add_get_documentation(
        cls, documentation: EndpointDocumentation, description: str | None = None
    ) -> bool:
        """
        Adds an OpenAPI documentation for a GET endpoint on this service.

        :param documentation: The OpenAPI documentation
        :type documentation: EndpointDocumentation
        :param description: A description to add to the documentation
        :type description: str | None
        :return: If the documentation was successfully added
        :rtype: bool
        """
        return cls.__add_api_documentation("get", documentation, description)

    @classmethod
    def add_post_documentation(
        cls, documentation: EndpointDocumentation, description: str | None = None
    ) -> bool:
        """
        Adds an OpenAPI documentation for a POST endpoint on this service.

        :param documentation: The OpenAPI documentation
        :type documentation: EndpointDocumentation
        :param description: A description to add to the documentation
        :type description: str | None
        :return: If the documentation was successfully added
        :rtype: bool
        """
        return cls.__add_api_documentation("post", documentation, description)

    @classmethod
    def add_delete_documentation(
        cls, documentation: EndpointDocumentation, description: str | None = None
    ) -> bool:
        """
        Adds an OpenAPI documentation for a DELETE endpoint on this service.

        :param documentation: The OpenAPI documentation
        :type documentation: EndpointDocumentation
        :param description: A description to add to the documentation
        :type description: str | None
        :return: If the documentation was successfully added
        :rtype: bool
        """
        return cls.__add_api_documentation("delete", documentation, description)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        """
        Handles incoming GET requests to this service.

        :param path: The sub path of the request
        :type path: str
        :return: The content to be sent back
        :rtype: dict[str, Any]
        """
        # pylint: disable=W0613
        return {}

    @classmethod
    def handle_post(cls, path: str, **kwargs) -> dict[str, Any]:
        """
        Handles incoming POST requests to this service.

        :param path: The sub path of the request
        :type path: str
        :return: The content to be sent back
        :rtype: dict[str, Any]
        """
        # pylint: disable=W0613
        return {}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        """
        Handles incoming DELETE requests to this service.

        :param path: The sub path of the request
        :type path: str
        :return: The content to be sent back
        :rtype: dict[str, Any]
        """
        # pylint: disable=W0613
        return {}

    @classmethod
    def parse_page(
        cls,
        page: str | int | None,
        page_size: str | int | None,
        max_page_size: int | None = None,
    ) -> tuple[int, int]:
        """
        Parses pagination values from request query parameters.

        :param page: The requested page number, starting at 1
        :type page: str | int | None
        :param page_size: The requested page size
        :type page_size: str | int | None
        :param max_page_size: The maximum allowed page size, defaults to cls.MAX_PAGE_SIZE
        :type max_page_size: int | None
        :return: Parsed page and page size
        :rtype: tuple[int, int]
        """
        if max_page_size is None:
            max_page_size = cls.MAX_PAGE_SIZE
        try:
            parsed_page = 1 if page is None else int(page)
            parsed_page_size = max_page_size if page_size is None else int(page_size)
        except (TypeError, ValueError) as exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid pagination parameters",
            ) from exception

        if parsed_page < 1 or parsed_page_size < 1 or parsed_page_size > max_page_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid pagination parameters",
            )

        return parsed_page, parsed_page_size

    @classmethod
    def get_persistent_storage(cls) -> dict[str, Any]:
        """
        Fetches the persistent storage of the state.

        :return: The persistent storage
        :rtype: dict[str, Any]
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            PersistentServiceStorage, search_filter={"service_id": cls.__name__}
        )
        if fetched_storage is None:
            return {}
        return fetched_storage.content

    @classmethod
    def set_persistent_storage(cls, content: dict[str, Any]) -> bool:
        """
        Updates the persistent storage of the state.

        :param content: The persistent storage content
        :type content: dict[str, Any]
        :return: If the persistent storage was updated successfully or not
        :rtype: bool
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            PersistentServiceStorage, search_filter={"service_id": cls.__name__}
        )
        if fetched_storage is None:
            fetched_storage = PersistentServiceStorage(
                service_id=cls.__name__, content={}
            )
        fetched_storage.content = content.copy()
        oid = db_manager.add_item(fetched_storage)
        return oid is not None
