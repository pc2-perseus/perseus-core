from typing import Any

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr


class MyProjectsConfiguration(BaseModel):
    model_config = ConfigDict(extra="allow")

    user_management_project_types: list[StrictStr] = Field(
        default_factory=list,
        description="Exact project types permitted to manage their own users. Empty denies all types.",
    )


class ProfileConfiguration(BaseModel):
    model_config = ConfigDict(extra="allow")

    account_requests_enabled: StrictBool = Field(
        default=False,
        description="Whether account requests are enabled.",
    )
    account_requests_terms_of_service: StrictStr = Field(
        default="",
        description="Terms of Service message for account requests, including multiline text.",
    )
    account_requests_privacy_policy: StrictStr = Field(
        default="",
        description="Privacy policy message for account requests, including multiline text.",
    )


class AndromedaModuleConfigurations(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    my_projects: MyProjectsConfiguration | None = Field(
        default=None,
        alias="my-projects",
        exclude_if=lambda value: value is None,
    )
    profile: ProfileConfiguration = Field(default_factory=ProfileConfiguration)


class AndromedaConfigurationResponse(BaseModel):
    enabled_modules: list[str] = Field(
        default_factory=list,
        description="Enabled Andromeda frontend modules.",
    )
    module_configurations: AndromedaModuleConfigurations = Field(
        default_factory=AndromedaModuleConfigurations,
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
