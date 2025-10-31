from abc import ABC, abstractmethod, ABCMeta
from typing import Type, Self

from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories.base import SQLAlchemyRepository
from db import init_db

from schemas.database import DBData


class AbstractUnitOfWork(ABC):

    @abstractmethod
    def __init__(self):
        raise NotImplementedError

    @abstractmethod
    async def __aenter__(self):
        raise NotImplementedError

    @abstractmethod
    async def __aexit__(self, *args):
        raise NotImplementedError

    @abstractmethod
    async def commit(self):
        raise NotImplementedError

    @abstractmethod
    async def rollback(self):
        raise NotImplementedError


class UnitOfWorkMeta(ABCMeta):
    def __new__(cls, name, bases, dct):
        annotations = dct.get('__annotations__', {})
        for repo_name, repo_class in annotations.items():
            if isinstance(repo_class, type) and issubclass(repo_class, SQLAlchemyRepository):
                dct[repo_name] = cls.create_property(f'_{repo_name}', repo_class)
            elif hasattr(repo_class, '__origin__'):  # Handle typing annotations
                # Skip typing annotations for now
                pass
        return super().__new__(cls, name, bases, dct)

    @staticmethod
    def create_property(private_name, repo_class: Type[SQLAlchemyRepository]):
        def prop(self):
            repo: Type[SQLAlchemyRepository] | None = getattr(self, private_name, None)
            if repo is None or repo.session != self.session:
                setattr(self, private_name, repo_class(self.session))

            return getattr(self, private_name)

        return property(prop)


class UnitOfWorkSQLAlchemy(AbstractUnitOfWork, metaclass=UnitOfWorkMeta):
    """
    This class is responsible for managing the database session and coordinating the interaction
    with the different repositories.
    """

    def __init__(self):
        """
        Initialize the UnitOfWork object by creating a new session.
        """
        db_data: DBData = init_db()
        self.session_factory = db_data.session_maker

    async def __aenter__(self) -> Self:
        """
        Context manager enter method.
        """
        self.session: AsyncSession | None = self.session_factory()
        return self

    async def __aexit__(self, *args):
        """
        Context manager exit method.
        """
        await self.session.rollback()
        await self.session.close()

    async def commit(self):
        """
        Commit the changes made to the database.
        """
        await self.session.commit()
        await self.session.rollback()

    async def rollback(self):
        """
        Rollback the changes made to the database.
        """
        await self.session.rollback()