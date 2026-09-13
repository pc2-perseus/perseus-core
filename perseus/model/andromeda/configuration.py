from typing import Any

from pydantic import BaseModel, Field


class AndromedaConfigurationResponse(BaseModel):
    enabled_modules: list[str] = Field(
        default_factory=list,
        description="Enabled Andromeda frontend modules.",
    )
    module_configurations: dict[str, Any] = Field(
        default_factory=dict,
        description="Module-specific Andromeda frontend configuration.",
    )
    theme: dict[str, Any] = Field(
        default_factory=dict,
        description="MUI theme options for the Andromeda frontend.",
    )
    icon_sm: str | None = Field(
        default=None,
        description="Base64 encoded small Andromeda icon image.",
    )
    icon_lg: str | None = Field(
        default=None,
        description="Base64 encoded large Andromeda icon image.",
    )
