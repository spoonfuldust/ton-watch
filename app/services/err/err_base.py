from typing import Any
from starlette import status as http_status
from fastapi import HTTPException


class BaseError(HTTPException):
    def __init__(self, status_code: int = http_status.HTTP_500_INTERNAL_SERVER_ERROR, detail: Any = None):
        super().__init__(status_code=status_code, detail=detail)

    def example(self, description: str):
        return BaseErrorExample(
            status_code=self.status_code,
            description=description
        )


class BaseErrorExample:
    def __init__(self, status_code: int, description: str):
        self.status_code = status_code
        self.description = description


class NotFoundException(BaseError):
    def __init__(self, status_code: int = http_status.HTTP_404_NOT_FOUND, detail: Any = None):
        super().__init__(status_code=status_code, detail=detail)