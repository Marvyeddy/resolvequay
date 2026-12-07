from typing import Annotated
from fastapi import Depends
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio.engine import create_async_engine
from server.core.config import config as cfg
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


async_engine = create_async_engine(url=cfg.database_url, pool_pre_ping=True)

AsyncSessionLocal = sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
