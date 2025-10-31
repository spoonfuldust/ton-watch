from fastapi import APIRouter

from configuration import Configuration


def get_router(conf: Configuration) -> APIRouter:
    router = APIRouter(
        prefix="/admin",
        tags=["admin"]
    )
    return router
