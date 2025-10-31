from typing import Callable

from fastapi import APIRouter

from api.routers import user, common
from configuration import Configuration


__all_method_routers__: list[Callable] = [
    user.get_router,
    common.get_router
]


def get_router(conf: Configuration) -> APIRouter:
    inner_router = APIRouter(
        prefix='/api' + conf.service.prefix,
    )

    for router_crud in __all_method_routers__:
        inner_router.include_router(router_crud(conf))
    return inner_router