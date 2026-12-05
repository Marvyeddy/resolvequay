import asyncio
import sys
import pytest
from httpx2 import ASGITransport, AsyncClient
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from server.core.config import config as cfg
from server.external.database import Base
from server.external.database import get_session
from server.main import app


@pytest_asyncio.fixture()
async def async_engine() -> AsyncEngine:

    engine = create_async_engine(url=cfg.test_database_url, pool_pre_ping=True)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture()
async def session(async_engine) -> AsyncSession:

    Session = sessionmaker(
        bind=async_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async with Session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(autouse=True)
async def test_db(async_engine):

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        yield
    finally:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture()
async def client(session) -> AsyncClient:

    async def overide_session():
        return session

    app.dependency_overrides[get_session] = overide_session

    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://localhost") as ac:
        yield ac

    app.dependency_overrides.clear()
