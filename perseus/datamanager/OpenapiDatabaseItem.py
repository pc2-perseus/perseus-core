from typing import Literal

from dataclasses import dataclass
from .DatabaseItem import DatabaseItem

OpenapiDatabaseItemMethod = Literal["get", "post", "delete"]


@dataclass(kw_only=True)
class OpenapiDatabaseItem(DatabaseItem):
    endpoint: str
    http_method: OpenapiDatabaseItemMethod
    openapi_specification: dict
