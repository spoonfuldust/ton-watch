from services.err.err_base import BaseError, BaseErrorExample
from starlette import status as http_status
from typing import Any


class NotFoundError(BaseError):
    def __init__(self, status_code: int = http_status.HTTP_404_NOT_FOUND, detail: Any = None):
        super().__init__(status_code=status_code, detail=detail)

    def example(self, description: str):
        return BaseErrorExample(
            status_code=self.status_code,
            description=description
        )