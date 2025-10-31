import logging
from http import client, HTTPStatus

from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from configuration import get_conf

conf = get_conf()


async def validation_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        headers=exc.headers,
        status_code=exc.status_code,
        content={"code": exc.status_code, "detail": exc.detail},
    )


class ErrorMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            response = await call_next(request)
            if response.status_code >= 500:
                response = JSONResponse(
                    headers=response.headers,
                    status_code=response.status_code,
                    content={
                        "code": response.status_code,
                        "detail": client.responses[response.status_code]
                    },
                )
                response.headers['Content-Length'] = str(len(response.body))
                return response
        except Exception as e:
            raise e
            return JSONResponse(
                status_code=500,
                content={"code": 500, "detail": HTTPStatus.INTERNAL_SERVER_ERROR.phrase},
            )
        return response
