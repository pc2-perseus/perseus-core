from fastapi import APIRouter

from perseus.datamanager import FrontendMenuItemIcon
from perseus.model.frontend.icons import AllowedIconsResponse

router: APIRouter = APIRouter()


@router.get("/allowed-icons", response_model=AllowedIconsResponse)
def allowed_icons() -> AllowedIconsResponse:
    return AllowedIconsResponse(icons=list(FrontendMenuItemIcon.__args__))
