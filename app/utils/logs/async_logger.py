import asyncio
import json
import logging
import math
import time
import uuid
from datetime import datetime
from logging.config import dictConfig

import aiofiles
from opensearchpy import AsyncOpenSearch
from starlette.datastructures import Headers
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from configuration import get_conf
from utils.logs.log_schemas import RequestLogSchema, ResponseLogSchema, BaseJsonLogSchema

conf = get_conf()

LOG_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            '()': 'utils.logs.async_logger.AsyncJSONFormatter',
        },
    },
    'handlers': {
        'json': {
            'formatter': 'json',
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        f'{conf.service.name}': {
            'handlers': ['json'],
            'level': conf.service.log_level,
            'propagate': False,
        },
        'uvicorn': {
            'handlers': ['json'],
            'level': 'INFO',
            'propagate': False,
        },
        'uvicorn.access': {
            'handlers': ['json'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}


class AsyncJSONFormatter(logging.Formatter):
    """
    Async JSON Formatter

    This one trying to write files as asynchronous as it possible :)
    Because there are a lot of logs.
    """

    @staticmethod
    def format(record: logging.LogRecord) -> str:
        """
        Formatting all useful information in one message

        :return: formatted message in json
        """
        now = datetime.fromtimestamp(
            record.created
        ).astimezone().replace(
            microsecond=0
        ).isoformat()
        message = record.getMessage()
        json_log_fields = BaseJsonLogSchema(
            id=uuid.uuid4().__str__(),
            thread=record.process,
            timestamp=now,
            level=record.levelno,
            level_name=record.levelname,
            message=message,
            source=record.name,
            app_name=conf.service.name,
            app_version=conf.service.version,
            app_env=conf.service.env,
        )

        if hasattr(record, 'request'):
            json_log_fields.request = record.request.model_dump()
        if hasattr(record, 'response'):
            json_log_fields.response = record.response.model_dump()

        return json.dumps(json_log_fields.model_dump(mode='json', by_alias=True), ensure_ascii=False)


class AsyncOpenSearchHandler(logging.Handler):
    """
    Async handler for OpenSearch
    """

    def __init__(self, es_client: AsyncOpenSearch):
        super().__init__()
        self.es_client = es_client
        self._loop = None

    def emit(self, record: logging.LogRecord):
        """
        Emit log to OpenSearch asynchronously
        """
        if self._loop is None:
            try:
                self._loop = asyncio.get_event_loop()
            except RuntimeError:
                self._loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self._loop)

        if self._loop.is_running():
            asyncio.create_task(self._emit_async(record))
        else:
            self._loop.run_until_complete(self._emit_async(record))

    async def _emit_async(self, record: logging.LogRecord):
        """
        Async emit to OpenSearch
        """
        try:
            log_data = json.loads(self.format(record))
            await self.es_client.index(
                index=conf.elk.index,
                body=log_data
            )
        except Exception:
            # If OpenSearch is not available, we don't want to crash the app
            pass


async def close_es_client(es_client: AsyncOpenSearch):
    """Close Elasticsearch client connection"""
    if es_client:
        await es_client.close()


class LogMiddleware(BaseHTTPMiddleware):

    def __init__(self, app, es_client: AsyncOpenSearch | None = None):
        super().__init__(app)
        logger = logging.getLogger(conf.service.name)
        logger.setLevel(logging.INFO)
        dictConfig(LOG_CONFIG)

        if not es_client:
            es_client = AsyncOpenSearch(
                hosts=[conf.elk.host],
                http_compress = True,
                http_auth=None,
                use_ssl = False,
                verify_certs = False,
                ssl_assert_hostname = False,
                ssl_show_warn = False
            )
        es_handler = AsyncOpenSearchHandler(es_client)
        es_handler.setFormatter(AsyncJSONFormatter())

        logger.addHandler(es_handler)

        self.es_client: AsyncOpenSearch = es_client
        self.logger: logging.Logger = logger

    @staticmethod
    async def get_protocol(request: Request) -> str:
        protocol = str(request.scope.get('type', ''))
        http_version = str(request.scope.get('http_version', ''))
        if protocol.lower() == 'http' and http_version:
            return f'{protocol.upper()}/{http_version}'

        return conf.service.empty_value

    @staticmethod
    async def set_body(request: Request, body: bytes) -> None:
        async def receive():
            return {'type': 'http.request', 'body': body}

        request._receive = receive

    @staticmethod
    def add_headers(headers: Headers, new_headers: dict[str, str]) -> Headers:
        new_list = headers.raw + [
            (key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in new_headers.items()
        ]

        return Headers(raw=new_list)

    async def get_body(self, request: Request) -> bytes:
        body = await request.body()
        await self.set_body(request, body)
        
        return body

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start_time = time.time()
        log_id = str(uuid.uuid4())
        exception_object = None

        try:
            raw_request_body = await request.body()
            await self.set_body(request, raw_request_body)
            raw_request_body = await self.get_body(request)
            request_body = raw_request_body.decode()
        except Exception:
            request_body = conf.service.empty_value

        server: tuple = request.scope.get('server', ('localhost', conf.service.port))
        request_headers: dict = dict(request.headers.items())
        
        try:
            response = await call_next(request)
            response_new_headers = self.add_headers(response.headers, {'log_id': log_id})
        except Exception as ex:
            import http
            response_body = bytes(
                http.HTTPStatus.INTERNAL_SERVER_ERROR.phrase.encode()
            )
            response = Response(
                content=response_body,
                status_code=http.HTTPStatus.INTERNAL_SERVER_ERROR,
                headers={'log_id': log_id}
            )
            exception_object = ex
            response_headers = {}
        else:
            response_headers = dict(response.headers.items())
            response_body = b''
            async for chunk in response.body_iterator:
                response_body += chunk
            response = Response(
                content=response_body,
                status_code=response.status_code,
                headers=dict(response_new_headers),
                media_type=response.media_type
            )
        duration: int = math.ceil((time.time() - start_time) * 1000)

        request_fields = RequestLogSchema(
            request_uri=str(request.url),
            request_id=request_headers.get('x-request-id', conf.service.empty_value),
            request_referer=request_headers.get('referer', conf.service.empty_value),
            request_protocol=await self.get_protocol(request),
            request_method=request.method,
            request_path=request.url.path,
            request_host=f'{server[0]}:{server[1]}',
            request_size=int(request_headers.get('content-length', 0)),
            request_content_type=request_headers.get('content-type', ''),
            request_headers=json.dumps(request_headers),
            request_body=request_body,
            request_direction='in',
            remote_ip=request.client.host if request.client else '',
            remote_port=request.client.port if request.client else conf.service.empty_value,
            client_ip=request_headers.get('x-real-ip', '')
        )
        responses_fields = ResponseLogSchema(
            response_status_code=response.status_code,
            response_size=int(response_headers.get('content-length', 0)),
            response_headers=json.dumps(response_headers),
            response_body=response_body.decode(errors='replace') if response.headers.get('content-type', '') == 'application/json' else "",
            duration=duration
        )
        message = (f'{"Error" if exception_object else "Response"} '
                   f'with status code {response.status_code} '
                   f'to the {request.method} request \"{str(request.url)}\", '
                   f'in {duration} ms')
        self.logger.info(
            message,
            extra={
                'request': request_fields,
                'response': responses_fields,
                'to_mask': True,
                'log_id': log_id
            },
            exc_info=exception_object,
        )
        return response