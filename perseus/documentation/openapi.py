from typing import Any


def openapi(schema: dict[str, Any]) -> dict[str, Any]:
    """
    Manipulate OpenAPI schema by removing the FastAPI auto-generated documentation for HTTP status code 422
    and remove the 'AdditionalProperties' field from responses
    and remove the auto-generated schemas
    and add dynamically added endpoint documentations

    :param schema: The auto-generated OpenAPI documentation
    :type: dict[str, Any]
    :return: The manipulated OpenAPI documentation
    :rtype: dict[str, Any]
    """
    try:
        for path in schema["paths"]:
            for method in schema["paths"][path]:
                if (
                    "422" in schema["paths"][path][method]["responses"]
                    and "created_by"
                    not in schema["paths"][path][method]["responses"]["422"]
                ):
                    schema["paths"][path][method]["responses"].pop("422", None)
                for response in schema["paths"][path][method]["responses"]:
                    if (
                        "application/json"
                        in schema["paths"][path][method]["responses"][response][
                            "content"
                        ]
                        and "additionalProperties"
                        in schema["paths"][path][method]["responses"][response][
                            "content"
                        ]["application/json"]["schema"]
                    ):  # pragma: no cover
                        schema["paths"][path][method]["responses"][response]["content"][
                            "application/json"
                        ]["schema"].pop("additionalProperties", None)
    except (KeyError, TypeError):  # pragma: no cover
        pass

    # Import lazily to avoid circular imports while perseus.datamanager is initializing.
    from perseus.datamanager import DatabaseManager, OpenapiDatabaseItem

    db_manager = DatabaseManager()
    items = db_manager.get_items(OpenapiDatabaseItem)

    if items is not None:
        for item in items:
            if item.endpoint not in schema["paths"]:
                schema["paths"][item.endpoint] = {}
            schema["paths"][item.endpoint][item.http_method] = (
                item.openapi_specification
            )

    return schema
