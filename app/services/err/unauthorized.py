from services.err.err_base import BaseError, BaseErrorExample
from starlette import status as http_status
from typing import Any


class NoPermissionsError(BaseError):
    def __init__(self, status_code: int = http_status.HTTP_403_FORBIDDEN, detail: Any = None):
        super().__init__(status_code=status_code, detail=detail)

    def example(self, description: str):
        return BaseErrorExample(
            status_code=self.status_code,
            description=description
        )

    def expired_token_err(self):
        raise BaseError(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail="token_expired"
        )

    def invalid_token_err(self):
        raise BaseError(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail="invalid_token"
        )

    def err(self):
        raise BaseError(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="no_permissions_for_this_action"
        )