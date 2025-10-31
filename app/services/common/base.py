import functools
from abc import abstractmethod, ABC
from typing import Generic, TypeVar, List, Callable

from sqlalchemy.exc import NoResultFound

from starlette import status

from db.models.base import DefaultModel
from db.repositories.base import AbstractRepository
from db.unit_of_work import UnitOfWorkSQLAlchemy
from schemas.auth import UserData
from services.err import NotFoundException

T = TypeVar('T', bound=DefaultModel)


class BaseService(Generic[T]):
    """
    **Only for one repository**

    Base service for communicating business services with repository
    Сarries out primary processing of data from the repository


    Example of service::

        from db.models import City
        from db.repositories import CityRepository
        from services.common.base import BaseService


        class CityService(BaseService[City]):
            _repository: CityRepository

            def _set_repository(self):
                self._repository = self.uow.cities

    """

    _repository: AbstractRepository
    """Repository for communicating"""

    def __init__(self, uow: UnitOfWorkSQLAlchemy, **kwargs):
        self.uow = uow
        self._set_repository()

    @abstractmethod
    def _set_repository(self):
        """
        Setting up _repository in child classes
        :return: None
        """

        pass


    async def create(self, **data) -> T:
        """
        Creates object via repository

        Example::

            async def some_function() -> None:
                await UserService(uow).create(
                    name='Gnida',
                ) <- this one will create user with name 'Gnida'

        :param data: dict with create data
        :return: Repository item
        """

        result = await self._repository.add_one(**data)
        return result

    async def update_by_id(self, **data) -> T:
        """
        You can proceed full model in this method

        **data must contain `'id'` field! (with id of updated item)**

        Using example::

            async def some_function() -> None:
                gnida: User = await UserService(uow).update_by_id(
                    id=228,
                    name='Gnida',
                ) <- this one will update user with id 228 to name 'Gnida'

        :param data: dict with update data
        :return: Updated model
        """

        _id = data.pop('id')
        try:
            result = await self._repository.update_by_id(_id, **data)
            return result
        except NoResultFound:
            raise NotFoundException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'not_found_{str(self._repository.model_cls).lower()}'
            )

    async def get_one_by_filters(self, **filters) -> T:
        """
        Returns one item by many filters

        Using example::

            async def some_function() -> None:
                mama: User = await UserService(uow).get_one_by_filters(
                    name='Mama',
                ) <- this one will find your mom :)

        :param filters: dict with filter params
        :return: Repository object
        """

        try:
            return await self._repository.find_one_first(**filters)
        except NoResultFound:
            raise NotFoundException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'not_found_{str(self._repository.model_cls).lower()}'
            )

    async def get_all(
            self,
            offset: int | None = None,
            limit: int | None = None
    ) -> List[T]:
        """
        Returns all objects

        Using example::

            async def some_function() -> None:
                fathers: list[Father] = await FatherService(uow).get_all(
                ) <- this one will find all your fathers!

        :param offset: query offset
        :param limit: query limit
        :return: list[Repository objects]
        """

        all_elements: List[T] = await self._repository.find_by(offset=offset, limit=limit)

        return [element for element in all_elements]

    async def get_one_by_id(self, _id: int) -> T:
        """
        Returns object by id, if there are no this object raises NotFoundException

        Using example::

            async def some_function() -> None:
                user: User = await UserService(uow).get_one_by_id(
                    _id=007
                ) <- This one will find james bond with button %)

        :param _id: int
        :return: Object
        """

        try:
            return await self._repository.find_one(id=_id)
        except NoResultFound:
            raise NotFoundException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'not_found_{str(self._repository.model_cls).lower()}'
            )

    async def delete_by_id(self, _id: int) -> None:
        """
        Returns nothing, just delete object by id

        Using example::

            async def some_function() -> None:
                await UserService(uow).delete_by_id(
                    _id=228
                )

        :param _id: int
        :return: None
        """

        try:
            result = await self._repository.delete(id=_id)
            return result
        except NoResultFound:
            raise NotFoundException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'not_found_{str(self._repository.model_cls).lower()}'
            )

    async def find_all_by_filters(self, **filters) -> list[T]:
        return await self._repository.find_by(**filters)

    @property
    def repository(self):
        return self._repository


class BaseSecureService(BaseService[T], ABC):

    def __init__(self, uow: UnitOfWorkSQLAlchemy, user_data: UserData):
        super().__init__(uow)

        self.user_data = user_data

        self.get_one_by_id = self.check_access(self.get_one_by_id)

    async def check(self, *args, **kwargs):
        """
        Checks for access to create, edit, get current item by user_data

        as example: label_id equality
        """
        raise NotImplementedError

    @staticmethod
    def check_access(func) -> Callable:
        """
        Function wrapper for checking access

        Using example::

            @check_access
            async def do_something_secured() -> None:
                # do something need user access with label_id etc...

        This function will raise NoPermissionsError if there are problems with authrorization

        :param func:
        :return:
        """

        @functools.wraps(func)
        async def check(self, *args, **kwargs) -> None:
            return self.check(func=func, *args, **kwargs)

        return check