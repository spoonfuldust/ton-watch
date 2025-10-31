from jwt import PyJWTError
from services.err.err_base import BaseError
from starlette import status as http_status


class JWTError:
    def cast_jwt_err(self, exc: PyJWTError):
        raise BaseError(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail=str(exc)
        )
