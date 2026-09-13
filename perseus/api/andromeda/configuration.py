from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException

from perseus.container import Container
from perseus.datamanager import AndromedaConfiguration, DatabaseManager
from perseus.model.andromeda.configuration import AndromedaConfigurationResponse

router: APIRouter = APIRouter(tags=["Andromeda"], prefix="/config")


@router.get(
    "",
    response_model=AndromedaConfigurationResponse,
    summary="Fetch the Andromeda configuration",
)
@inject
def get_configuration(
    db_manager: Annotated[DatabaseManager, Depends(Provide[Container.db_manager])],
) -> AndromedaConfigurationResponse:
    configuration = db_manager.get_item(AndromedaConfiguration)

    if configuration is None:
        raise HTTPException(status_code=404, detail="Config not found")

    return AndromedaConfigurationResponse(
        enabled_modules=configuration.enabled_modules,
        module_configurations=configuration.module_configurations,
        theme=configuration.theme,
        icon_sm=configuration.icon_sm,
        icon_lg=configuration.icon_lg,
    )
