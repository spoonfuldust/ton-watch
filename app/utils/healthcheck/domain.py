from abc import ABC, abstractmethod

from utils.healthcheck.enum import HealthCheckStatusEnum


class HealthCheckInterface(ABC):
    _connection_uri: str
    _alias: str
    _message: str | None = ""

    @classmethod
    def set_connection_uri(cls, value: str) -> None:
        """ConnectionUri will be the value that is requested to check the health of an endpoint."""
        pass

    @classmethod
    def set_name(cls, value: str) -> None:
        """The Name is the friendly name of the health object."""
        pass

    @classmethod
    def get_service(cls) -> str:
        """The Service is a definition of what kind of endpoint we are checking on."""
        pass

    @abstractmethod
    async def __check_health__(self) -> HealthCheckStatusEnum:
        """Requests data from the endpoint to validate health."""
        pass

    @property
    def alias(self):
        return self._alias

    @property
    def message(self):
        return self._message
