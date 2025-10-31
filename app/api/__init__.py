from typing import Annotated

from starlette.requests import Request

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from configuration import Configuration, get_conf
from db.unit_of_work import UnitOfWorkSQLAlchemy, AbstractUnitOfWork

from schemas.auth import UserData
from utils.auth import get_user_data_from_token

ConfDepends = Annotated[Configuration, Depends(get_conf)]
"Annotation for getting configuration."

HTTPBearerDepends = Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]
"Annotation for getting user token."


async def get_user_data(request: Request, jwt_token: HTTPBearerDepends, conf: ConfDepends) -> UserData | None:
    return await get_user_data_from_token(request.url.path, jwt_token.credentials, conf)

UserDepends = Annotated[UserData, Depends(get_user_data)]
"Annotation for getting user data."


async def get_uow() -> UnitOfWorkSQLAlchemy:
    async with UnitOfWorkSQLAlchemy() as uow:
        yield uow


UOWDepends = Annotated[AbstractUnitOfWork, Depends(get_uow)]
"Annotation for getting UOW object."