from fastapi import APIRouter

from .icons import router as icons_router

router: APIRouter = APIRouter(
    prefix="/frontend-configuration",
    tags=["Frontend Configuration"],
)
router.include_router(icons_router)
