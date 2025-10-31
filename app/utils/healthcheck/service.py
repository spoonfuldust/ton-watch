from utils.healthcheck.domain import HealthCheckInterface
from utils.healthcheck.model import HealthCheckModel, HealthCheckEntityModel
from utils.healthcheck.enum import HealthCheckStatusEnum
from typing import Any
from datetime import datetime, timedelta


class HealthCheckFactory:
    _health_items: list[HealthCheckInterface]
    _health: HealthCheckModel

    def __init__(self) -> None:
        self._health_items = list()

    def add(self, item: HealthCheckInterface) -> None:
        self._health_items.append(item)

    def __start_timer__(self, entity_timer: bool) -> None:
        if entity_timer:
            self._entity_start_time = datetime.now()
        else:
            self._total_start_time = datetime.now()

    def __stop_timer__(self, entity_timer: bool) -> None:
        if entity_timer:
            self._entity_stop_time = datetime.now()
        else:
            self._total_stop_time = datetime.now()

    def __get_time_taken__(self, entity_timer: bool) -> timedelta:
        if entity_timer:
            return self._entity_stop_time - self._entity_start_time
        return self._total_stop_time - self._total_start_time

    def __dump_model__(self, model: HealthCheckModel) -> dict[str, Any]:
        """This goes and convert python objects to something a json object."""
        l = list()
        for i in model.entities:
            i.status = i.status.value
            i.time_taken = str(i.time_taken)
            l.append(dict(i))

        model.entities = l
        model.status = model.status.value
        model.total_time_taken = str(model.total_time_taken)

        return dict(model)

    async def check(self) -> dict[str, Any]:
        self._health = HealthCheckModel()
        self.__start_timer__(False)
        for i in self._health_items:
            item = HealthCheckEntityModel(
                alias=i.alias
            )

            # Track how long the entity took to respond
            self.__start_timer__(True)
            try:
                item.status = await i.__check_health__()
                item.message = i.message
            except Exception as exc:
                item.status = HealthCheckStatusEnum.UNHEALTHY
                item.message = str(exc)
            self.__stop_timer__(True)
            item.time_taken = int(self.__get_time_taken__(True) / timedelta(milliseconds=1))

            if item.status == HealthCheckStatusEnum.UNHEALTHY:
                self._health.status = HealthCheckStatusEnum.UNHEALTHY

            self._health.entities.append(item)
        self.__stop_timer__(False)
        self._health.total_time_taken = int(self.__get_time_taken__(False) / timedelta(milliseconds=1))

        return self._health.model_dump()
