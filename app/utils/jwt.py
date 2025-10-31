import jwt
from typing import Dict, Any

from configuration import get_conf
from schemas.auth import UserData
from schemas.user import User
from utils.err.jwt_error import JWTError

conf = get_conf()


def _get_jwt_data(token: str, secret_key: str) -> dict:
    try:
        return jwt.decode(
            token,
            secret_key,
            algorithms=[conf.jwt.algorithm],
            options={"verify_exp": conf.service.env == 'prod'}
        )
    except jwt.PyJWTError as exc:
        JWTError().cast_jwt_err(exc)


def get_user_data_from_jwt(token: str, secret_key: str) -> UserData:
    data = _get_jwt_data(token, secret_key)

    return UserData(**data)