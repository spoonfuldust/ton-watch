from pydantic import BaseModel
from utils.healthcheck.enum import HealthCheckStatusEnum
from typing import List
from datetime import timedelta


class HealthCheckEntityModel(BaseModel):
    alias: str
    status: HealthCheckStatusEnum = HealthCheckStatusEnum.HEALTHY
    message: str | None = None
    time_taken: int = 0


class HealthCheckModel(BaseModel):
    status: HealthCheckStatusEnum = HealthCheckStatusEnum.HEALTHY
    entities: List[HealthCheckEntityModel] = []
    total_time_taken: int = 0
