import logging
import os
from datetime import datetime

from redis.asyncio import Redis
from dotenv import load_dotenv
from pydantic import SecretStr, model_validator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)


class PostgresConfiguration(BaseSettings):
    host: str
    port: int
    user: str
    password: SecretStr
    name: str
    pool_size: int = 5
    max_overflow: int = 5
    pool_timeout: int = 30
    pool_recycle: int = 300
    connection_type: str = 'postgresql+asyncpg'
    connection_url: str | None = None
    crt_file: str = "/root/.postgresql/root.crt"

    @model_validator(mode='after')
    def assemble_connection_url(self):
        self.connection_url = (f'{self.connection_type}://{self.user}:{self.password.get_secret_value()}'
                               f'@{self.host}:{self.port}/{self.name}?ssl=require')
        return self

    model_config = SettingsConfigDict(
        env_prefix='POSTGRES_',
    )

class ELKConfiguration(BaseSettings):
    host: str
    username: str
    password: str
    index: str | None = None

    model_config = SettingsConfigDict(
        env_prefix='ELK_',
    )


class ServiceConfiguration(BaseSettings):
    prefix: str
    name: str
    version: str
    env: str
    port: int
    host: str
    log_level: int
    empty_value: str = 'UNEXPECTED'
    log_file: str
    token: SecretStr

    model_config = SettingsConfigDict(
        env_prefix='SERVICE_',
    )


class JWTConfiguration(BaseSettings):
    secret_key: SecretStr
    algorithm: str = 'HS256'
    model_config = SettingsConfigDict(
        env_prefix='JWT_',
    )


class RedisConfiguration(BaseSettings):
    host: str
    port: int
    password: SecretStr
    username: str = '0'
    db: int = 0
    connection_uri: str | None = None

    redis: Redis | None = None

    @model_validator(mode='after')
    def assemble_connection_url(self):
        logging.info(
            f"{self.host}"
            f"{self.port}"
            f"{self.password}"
            f"{self.username}"
        )
        self.redis = Redis(
            host=self.host,
            port=self.port,
            password=self.password.get_secret_value(),
            username=self.username,
            db=self.db,
        )
        return self

    model_config = SettingsConfigDict(
        env_prefix='REDIS_',
    )


class RabbitMQConfiguration(BaseSettings):
    user: str
    password: SecretStr
    host: str
    port: int
    connection_uri: str | None = None

    model_config = SettingsConfigDict(
        env_prefix="RABBITMQ_"
    )

    @model_validator(mode="after")
    def assemble_connection_url(self):
        self.connection_uri = (f'pyamqp://{self.user}:{self.password.get_secret_value()}'
                               f'@{self.host}:{self.port}//')
        return self


class CacheConfiguration(BaseSettings):
    price_time: int = Field(12, description="Price cache time (in hours)")
    ticket_status_time: int = Field(3, description="Ticket status cache time (in hours)")

    model_config = SettingsConfigDict(
        env_prefix="CACHE_"
    )

class S3StorageConfiguration(BaseSettings):
    access_key_id: str
    secret_access_key: SecretStr

    endpoint_url: str

    flowerave_bucket: str = 'flowerave-general'

    model_config = SettingsConfigDict(
        env_prefix='S3_',
    )

class SentryConfiguration(BaseSettings):
    protocol: str = 'http'
    public_key: str
    host: str
    project_id: str

    connection_uri: str | None = None

    model_config = SettingsConfigDict(
        env_prefix="SENTRY_"
    )

    @model_validator(mode="after")
    def assemble_connection_url(self):
        self.connection_uri = f'{self.protocol}://{self.public_key}@{self.host}/{self.project_id}'
        return self

class IndexerConfiguration(BaseSettings):
    finality_lag: int = Field(2, description="Number of blocks to wait for finality")
    batch_size: int = Field(100, description="Batch size for event insertion")
    max_parallel_blocks: int = Field(10, description="Maximum parallel blocks to process")
    metrics_enabled: bool = Field(True, description="Enable metrics collection")
    prometheus_port: int = Field(9090, description="Prometheus metrics port")
    
    ton_liteserver_index: int = Field(0, description="TON LiteServer index")
    ton_trust_level: int = Field(2, description="TON LiteServer trust level")
    ton_timeout: int = Field(15, description="TON LiteServer timeout in seconds")
    ton_network: str = Field("mainnet", description="TON network: mainnet or testnet")
    
    model_config = SettingsConfigDict(
        env_prefix='INDEXER_',
    )


class Configuration(BaseSettings):
    jwt: JWTConfiguration
    service: ServiceConfiguration
    sentry: SentryConfiguration
    redis: RedisConfiguration
    s3: S3StorageConfiguration
    rabbitmq: RabbitMQConfiguration
    elk: ELKConfiguration
    postgres: PostgresConfiguration
    cache: CacheConfiguration
    indexer: IndexerConfiguration

    def __init__(self, *args, **kwargs) -> None:
        for key, value in self.__annotations__.items():
            kwargs[key] = value()
        super().__init__(*args, **kwargs)

    def update_index(self):
        dtn = datetime.now()
        self.elk.index = f"backend-{self.service.name}-{dtn.year}.{dtn.month}.{dtn.day}"

    @model_validator(mode='after')
    def create_index(self):
        self.update_index()
        return self

    model_config = SettingsConfigDict()


def get_conf() -> Configuration:
    conf = Configuration()
    return conf