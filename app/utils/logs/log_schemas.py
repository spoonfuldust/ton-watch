import uuid

from pydantic import BaseModel, Field, ConfigDict
from configuration import get_conf

conf = get_conf()


class BaseJsonLogSchema(BaseModel):
    id: str
    thread: int | str
    level: int
    level_name: str
    message: str
    source: str
    timestamp: str = Field(..., alias='@timestamp')
    app_name: str
    app_version: str
    app_env: str
    exceptions: list[str] | str | None = None
    trace_id: str | None = None
    span_id: str | None = None
    parent_id: str | None = None

    model_config: ConfigDict = ConfigDict(
        populate_by_name=True,
        extra='allow'
    )


class RequestLogSchema(BaseModel):
    request_uri: str
    request_id: str
    request_referer: str
    request_protocol: str
    request_method: str
    request_path: str
    request_host: str
    request_size: int
    request_content_type: str
    request_headers: str
    request_body: str
    request_direction: str
    remote_ip: str
    remote_port: int | str = conf.service.empty_value
    client_ip: str

class ResponseLogSchema(BaseModel):
    response_status_code: int
    response_size: int
    response_headers: str
    response_body: str
    duration: int
