from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Limit
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationPropertyType,
    EndpointDocumentationProperty,
)
from perseus.services import BaseService


class LimitManager(BaseService):
    @classmethod
    def initialize(cls):
        pass

    @classmethod
    def get_post_documentation(cls) -> EndpointDocumentation:
        post_limit = EndpointDocumentation("limit", "Create or update a limit")
        post_limit.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "limit_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "item_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "name",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "display_unit_factor",
                    EndpointDocumentationPropertyType.NUMBER,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_limit.add_response(
            200,
            "Limit was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_limit.add_response(
            400,
            "Invalid request",
            [
                EndpointDocumentationProperty(
                    "detail", EndpointDocumentationPropertyType.STRING
                )
            ],
            {"detail": "Invalid request"},
        )

        return post_limit

    @classmethod
    def handle_post(
        cls,
        path: str,
        limit_id: str | None = None,
        item_id: str | None = None,
        name: str | None = None,
        display_unit: str | None = None,
        display_unit_factor: float | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()
        if limit_id is not None:
            all_limits = db_manager.get_items(Limit)
            if all_limits is None:
                return {"result": False}
            limit = None
            for l in all_limits:
                if str(l.db_id) == limit_id:
                    limit = l
            if limit is None:
                return {"result": False}
            if name is not None:
                limit.name = name
            limit.display_unit = display_unit
            if display_unit_factor is not None:
                limit.display_unit_factor = display_unit_factor
            oid = db_manager.add_item(limit)
            if oid is not None:
                return {"result": True}
        if limit_id is None and item_id is not None and name is not None:
            limit = Limit(
                id=item_id,
                name=name,
                display_unit=display_unit,
                display_unit_factor=(
                    display_unit_factor if display_unit_factor is not None else 1
                ),
            )
            oid = db_manager.add_item(limit)
            if oid is not None:
                return {"result": True}

        raise HTTPException(status_code=400, detail="Invalid request")
