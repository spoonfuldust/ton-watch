import asyncio
import logging
from functools import wraps
from typing import Any, Callable, Optional, TypeVar, Coroutine, TYPE_CHECKING

from db.unit_of_work import UnitOfWorkSQLAlchemy

if TYPE_CHECKING:
    from services.business import BaseBusinessService

F = TypeVar('F', bound=Callable[..., Coroutine[Any, Any, Any]])


def single_session(
        need_commit: bool = False,
        method_before_call: Optional[Callable[['BaseBusinessService'], Coroutine[Any, Any, None]]] = None,
        method_after_call: Optional[Callable[['BaseBusinessService'], Coroutine[Any, Any, None]]] = None,
        timeout: float = 30.0,
) -> Callable[[F], F]:
    """
    Decorator to manage a SQLAlchemy unit-of-work around a business service method.

    Using example ::

        class SomeBusinessService(BaseBusinessService):

            user_service: UserService

            @single_session() # be accuracy with () symbols
            asyncio def some_database_interaction() -> None:
                await self.user_service.find_one_by_id(22)


    If you need to commit your changes you can just say this to single_session

    Example ::

        class SomeBusinessService(BaseBusinessService):

            user_service: UserService

            @single_session(need_commit=True)
            asyncio def some_database_interaction() -> None:
                await self.user_service.delete_by_id(22)



    :param need_commit: If True, commit the transaction after successful execution.
    :param method_before_call: Optional async hook to call before the method runs (single_session pulls 'self' object into this one, use static methods).
    :param method_after_call: Optional async hook to call after the method completes (single_session pulls 'self' object into this one, use static methods).
    :param timeout: Maximum seconds to allow method execution before timeout rollback.
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(self: 'BaseBusinessService', *args: Any, **kwargs: Any) -> Any:

            before = method_before_call or getattr(self, '_amethod_before_call', None)
            after = method_after_call or getattr(self, '_amethod_after_call', None)

            logging.debug(f"Starting session for {self.__class__.__name__}.{func.__name__}")

            async with UnitOfWorkSQLAlchemy() as uow:
                self.uow = uow
                try:
                    if before:
                        await before(self)

                    result = await asyncio.wait_for(
                        func(self, *args, **kwargs),
                        timeout=timeout
                    )

                    if after:
                        await after(self)

                    if need_commit:
                        await uow.commit()

                    return result
                except asyncio.TimeoutError:
                    await uow.rollback()
                    logging.error(f"Timeout in {func.__name__}, rolled back transaction.")
                    raise
                except Exception as exc:
                    await uow.rollback()
                    logging.error(f"Error in {func.__name__}: {exc}, rolled back transaction.")
                    raise exc
                finally:
                    logging.debug(f"Session closed for {self.__class__.__name__}.{func.__name__}")

        return wrapper

    return decorator
