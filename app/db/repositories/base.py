from abc import abstractmethod, ABC
from typing import Generic, TypeVar, List, Type

from sqlalchemy.exc import NoResultFound

from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import select, insert, delete, update
from sqlalchemy.orm import Query

from db.models.base import DefaultModel, TimeBasedModel

T = TypeVar('T', bound=DefaultModel)


class AbstractRepository(Generic[T], ABC):
    _model_cls: Type[DefaultModel] = None
    "Model class"

    @abstractmethod
    async def add_one(self, *args, **kwargs) -> T:
        raise NotImplementedError

    @abstractmethod
    async def find_all(self, *args, **kwargs) -> List[T]:
        raise NotImplementedError

    @abstractmethod
    async def find_by(self, *args, **kwargs) -> List[T]:
        raise NotImplementedError

    @abstractmethod
    async def find_one(self, *args, **kwargs) -> T | None:
        raise NotImplementedError

    @abstractmethod
    async def find_one_first(self, *args, **kwargs) -> T | None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, *args, **kwargs) -> None:
        raise NotImplementedError

    @abstractmethod
    async def update_by_id(self, id_: int, **data) -> T:
        raise NotImplementedError

    @property
    def model_cls(self) -> str:
        return self._model_cls.__tablename__


class SQLAlchemyRepository(AbstractRepository[T], ABC):
    """
    Base repository for UOW

    How to implement this one?
    Simple example::

        from db.models import City
        from db.repositories import SQLAlchemyRepository


        class CityRepository(SQLAlchemyRepository[City]):
            _model_cls = City


    """

    session: AsyncSession = None

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_one(self, **data) -> T:
        """
        Adds new _model_cls object in database
        Example:::

            # some code ...
            await self.uow.users.add_one(
                name="John",
                second_name="Smith",
                ... other data ...
            )

        :param data: all model parameters
        :return:
        """
        query = insert(self._model_cls).values(**data).returning(self._model_cls)
        res = await self.session.execute(query)
        return res.scalar_one()

    async def find_all(self, desc: bool = True) -> List[T]:
        """
        Returns all objects

        :param desc: ordering
        :return: list[Type[_model_cls]]
        """

        query = select(self._model_cls)
        query = await self.order_by_custom(query, desc)
        res = await self.session.execute(query)
        res = [row for row in res.scalars().all()]
        return res

    async def find_by(
            self,
            desc: bool = True,
            offset: int | None = None,
            limit: int | None = None,
            **filters
    ) -> List[T]:
        """
        Filtering all objects by filters %)

        Example:::

            # other code...
            gnida_users: list[User] = await self.uow.users.find_by(
                name="Gnida"
            ) # <- this one finds all users with name "Gnida"

        :param desc: ordering
        :param offset: offset
        :param limit: limit
        :param filters: filters
        :return: list[Type[self._model_cls]]
        """
        query = select(self._model_cls).filter_by(**filters)
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)

        query = await self.order_by_custom(query, desc)
        res = await self.session.execute(query)
        res = [row for row in res.scalars().all()]
        return res

    async def find_one(self, **filters) -> T | None:
        """
        Finds one object of _model_cls
        if there are no object raises `NoResultFound`

        Example:::

            # other code...
            gnida: User = await self.uow.users.find_one(
                name="Gnida"
            ) # <- this one finds only one Gnida


        :param filters: dict
        :return: Type[self._model_cls]
        """
        query = select(self._model_cls).filter_by(**filters)
        res = await self.session.execute(query)
        res = res.scalars().one()
        if not res:
            raise NoResultFound
        return res

    async def find_one_first(self, **filters) -> T | None:
        """
        Finds one object of _model_cls
        if there are no object raises `NoResultFound`

        Example:::

            # other code...
            gnida: User = await self.uow.users.find_one_first(
                name="Gnida"
            ) # <- this one finds only first Gnida if there are many Gnida

        :param filters: dict
        :return: Type[self._model_cls]
        """
        query = select(self._model_cls).filter_by(**filters)
        res = await self.session.execute(query)
        res = res.scalars().first()
        if not res:
            raise NoResultFound
        return res

    async def delete(self, **filters) -> None:
        """
        Deletes all object by filters
        Example::

            # other code...
            gnida: User = await self.uow.users.delete(
                name="Gnida"
            ) # <- this one will remove all Gnida users


        :param filters: dict
        :return: None
        """

        await self.find_by(**filters)
        query = delete(self._model_cls).filter_by(**filters)
        await self.session.execute(query)

    async def update_by_id(self, id_: int, **data) -> T:
        """
        Updates object by id

        Example::

            # other code...
            gnida: User = await self.uow.users.update_by_id(
                id_=228,
                name="Gnida"
            ) # <- this one will be Gnida too!

        :param id_: updatable object id
        :param data: updated parameters
        :return:
        """

        query = update(self._model_cls).where(self._model_cls.id == id_).values(**data).returning(self._model_cls)
        res = await self.session.execute(query)
        if not res:
            raise NoResultFound
        return res.scalars().one()

    @staticmethod
    async def paginate_query(query: Query, page: int = 0, per_page: int = 25) -> Query:
        return query.offset(page * per_page).limit(per_page)

    async def order_by_custom(self, query: Query, desc: bool) -> Query:
        order_type = (self._model_cls.created_at if isinstance(self._model_cls, TimeBasedModel)
                      else self._model_cls.id)

        if desc:
            query = query.order_by(order_type.desc())
        else:
            query = query.order_by(order_type)

        return query