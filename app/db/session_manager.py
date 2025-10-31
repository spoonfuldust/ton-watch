from typing import Optional
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncEngine
import ssl
import os

from configuration import get_conf, Configuration
from schemas.database import DBData


class DatabaseSessionManager:
    _instance: Optional['DatabaseSessionManager'] = None
    _engine: Optional[AsyncEngine] = None
    _session_maker = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._initialize_connection()
            self._initialized = True

    def _initialize_connection(self):
        conf: Configuration = get_conf()

        if os.getenv("IS_AUTOTESTS") != "TRUE":
            ssl_context = ssl.create_default_context(cafile=conf.postgres.crt_file)
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
        else:
            ssl_context = False

        self._engine = create_async_engine(
            url=f"{conf.postgres.connection_url}",
            echo=False,
            pool_size=conf.postgres.pool_size,
            max_overflow=conf.postgres.max_overflow,
            pool_timeout=conf.postgres.pool_timeout,
            pool_recycle=conf.postgres.pool_recycle,
            pool_pre_ping=True,
            connect_args={
                "ssl": ssl_context,
                "command_timeout": 5
            }
        )
        self._session_maker = async_sessionmaker(self._engine)

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @property
    def session_maker(self):
        return self._session_maker

    def get_db_data(self) -> DBData:
        return DBData(
            engine=self._engine,
            session_maker=self._session_maker
        )