from fastapi import HTTPException
from pydantic import ValidationError

from perseus.datamanager import AndromedaConfiguration, DatabaseManager, Project
from perseus.model.andromeda.configuration import MyProjectsConfiguration


def require_user_management(project: Project) -> None:
    """Check project eligibility in addition to the caller's existing authorization."""
    configuration = DatabaseManager().get_item(AndromedaConfiguration)
    allowed_types = []
    if configuration is not None and isinstance(
        configuration.module_configurations, dict
    ):
        try:
            module = MyProjectsConfiguration.model_validate(
                configuration.module_configurations.get("my-projects", {})
            )
            allowed_types = module.user_management_project_types
        except ValidationError:
            # Invalid legacy configuration must also fail closed.
            pass

    if project.project_type is None or project.project_type not in allowed_types:
        raise HTTPException(
            status_code=403,
            detail="This project is currently not able to manage its own users.",
        )
