from fastapi import APIRouter

router: APIRouter = APIRouter(
    tags=["Andromeda - Project Management"], prefix="/project"
)

from . import invitations, users
