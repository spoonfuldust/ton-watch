from fastapi import APIRouter

from configuration import Configuration


def get_router(conf: Configuration) -> APIRouter:
    router = APIRouter(
        prefix="/superadmin",
        tags=["superadmin"]
    )
    return router
