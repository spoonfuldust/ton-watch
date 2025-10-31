from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch
from sentry_sdk.integrations.asgi import SentryAsgiMiddleware
from starlette.exceptions import HTTPException as StarletteHttpException
from starlette.middleware.cors import CORSMiddleware

from api.routers import get_router
from configuration import get_conf
from utils.err_handlers import ErrorMiddleware, validation_exception_handler
from utils.healthcheck import HealthCheckFactory, health_check_route
from utils.logs import LogMiddleware
from utils.logs.async_logger import close_es_client

conf = get_conf()
if conf.service.env != 'local':
    sentry_sdk.init(
        dsn=conf.sentry.connection_uri,
        enable_tracing=True,
        traces_sample_rate=1.0,
        profiles_sample_rate=1.0,
        environment=conf.service.env,
        release=f"{conf.service.version}@{conf.service.name}"
    )

@asynccontextmanager
async def lifespan(application: FastAPI):
    yield
    # Close ES client on shutdown
    try:
        await close_es_client(es_client)
    except Exception:
        pass


common_prefix = f'/api{conf.service.prefix}'

app = FastAPI(
    title=conf.service.name + ' ' + conf.service.env,
    version="0.1",
    docs_url=common_prefix + '/docs_old',
    openapi_url=common_prefix + "/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)

es_client = AsyncOpenSearch(
    hosts=[conf.elk.host],
    http_compress = True,
    http_auth=None,
    use_ssl = False,
    verify_certs = False,
    ssl_assert_hostname = False,
    ssl_show_warn = False
)

def healthcheck() -> HealthCheckFactory:
    _healthChecks = HealthCheckFactory()
    # Add health checks as needed
    # _healthChecks.add(interfaces.HealthCheckDatabase(conf))
    # _healthChecks.add(interfaces.HealthCheckRabbitMQCelery(conf))
    # _healthChecks.add(interfaces.HealthCheckRedis(conf))
    # _healthChecks.add(interfaces.HealthCheckOpenSearch(es_client))
    # _healthChecks.add(interfaces.HealthCheckSentrySDK(conf))

    return _healthChecks



def setup_application(application: FastAPI) -> None:
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(SentryAsgiMiddleware)
    application.add_middleware(
        LogMiddleware,
        es_client=es_client,
    )
    application.add_middleware(ErrorMiddleware)
    application.exception_handler(StarletteHttpException)(validation_exception_handler)

    application.add_api_route(common_prefix + '/_health', endpoint=health_check_route(factory=healthcheck()))
    application.include_router(get_router(conf))


setup_application(app)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app="main:app", host=conf.service.host, port=conf.service.port, reload=True)
