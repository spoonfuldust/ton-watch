from pydantic import BaseModel
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, AsyncEngine


class DBData(BaseModel):
    engine: AsyncEngine
    session_maker: async_sessionmaker[AsyncSession]

    class Config:
        arbitrary_types_allowed = True