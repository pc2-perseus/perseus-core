import pathlib
from typing import Any

from perseus.security import CoreRoleName
from perseus.utils import tail
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class ProductionLogs(BaseService):
    @classmethod
    def initialize(cls):
        ProductionLogs.add_permission(CoreRoleName.OWNER)
        ProductionLogs.add_permission(CoreRoleName.SECURITY_MANAGER)
        ProductionLogs.add_frontend_menu_item("Production Logs", "FormatAlignLeft")

        get_doc = EndpointDocumentation(
            "{lines_offset}", "Get last 250 log entries starting from the given offset"
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="lines_offset",
                description="Offset (number of trailing lines to skip) before reading the last 250 lines",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.NUMBER,
                required=True,
            )
        )
        get_doc.add_response(
            200,
            "Last 250 log entries retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "lines",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.STRING,
                    ),
                ),
            ],
            {
                "lines": [
                    "2024-11-14 10:15:42,449 - ERROR - PERSEUS ran into an error while fetching new projects from"
                    + " source NHR_JARDS. It will try again in the next iteration.",
                    "2024-11-14 10:25:00,000 - INFO - Cronjob send_notifications started",
                    "2024-11-14 10:25:00,001 - INFO - Cronjob session_cleanup started",
                    "2024-11-14 10:25:00,001 - INFO - Cronjob restore started",
                    "2024-11-14 10:25:00,003 - INFO - Cronjob restore finished",
                    "2024-11-14 10:25:00,008 - INFO - Cronjob send_notifications finished",
                    "2024-11-14 10:25:00,008 - INFO - Cronjob session_cleanup finished",
                    "2024-11-14 10:25:02,059 - INFO - RANDOM_IP requested GET /validate",
                ]
            },
        )

        ProductionLogs.add_get_documentation(
            get_doc,
            "Get last 250 log entries vom production log. Contains access log and general messages like state of cron jobs.",
        )

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        file_path = f"{pathlib.Path(__file__).parent.resolve()}/../../logs/today.log"
        return {"lines": tail(file_path, 250, int(path))}
