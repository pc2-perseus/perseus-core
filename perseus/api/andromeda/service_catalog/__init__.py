from fastapi import APIRouter

from .available import router as available_router
from .items import router as items_router
from .requests import router as requests_router

router: APIRouter = APIRouter(
    tags=["Andromeda - Service Catalog"], prefix="/service-catalog"
)
router.include_router(items_router)
router.include_router(available_router)
router.include_router(requests_router)
