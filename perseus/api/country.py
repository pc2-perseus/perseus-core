from fastapi import APIRouter

from perseus.datamanager import Country

country_router: APIRouter = APIRouter()


@country_router.get("/country", tags=["General"])
async def get_countries():
    # pylint: disable=C0116
    return {"countries": [{"name": c.value, "iso_code": c.name} for c in Country]}


@country_router.get("/country/{iso_code}", tags=["General"])
async def get_country(iso_code: str):
    # pylint: disable=C0116
    if iso_code in Country.__members__:
        return {"iso_code": iso_code, "name": Country[iso_code].value}
    return {"iso_code": iso_code, "name": Country.UNDEFINED.value}
