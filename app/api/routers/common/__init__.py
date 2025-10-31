from fastapi import APIRouter

from configuration import Configuration


def get_router(conf: Configuration) -> APIRouter:
    router = APIRouter(
        prefix="/common",
        tags=["common"]
    )
    return router