from dataclasses import dataclass, field
from typing import Any

from perseus.datamanager.DatabaseItem import DatabaseItem

DEFAULT_PRIMARY_COLOR = "#1495bf"


@dataclass(kw_only=True)
class AndromedaConfiguration(DatabaseItem):
    """
    This class represents the configuration for Andromeda.

    :param enabled_modules: A list of enabled Andromeda modules
    :type id: list[str]
    :param module_configurations: The configuration of individual modules
    :type module_configurations: dict[str, Any]
    :param theme: MUI theme options for the Andromeda frontend
    :type theme: dict[str, Any]
    :param icon_sm: Base64 encoded small Andromeda icon image
    :type icon_sm: str | None
    :param icon_lg: Base64 encoded large Andromeda icon image
    :type icon_lg: str | None
    """

    enabled_modules: list[str]
    module_configurations: dict[str, Any]
    theme: dict[str, Any] = field(default_factory=dict)
    icon_sm: str | None = None
    icon_lg: str | None = None
