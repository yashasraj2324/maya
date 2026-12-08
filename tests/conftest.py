import os

import pytest
import pytest_asyncio

from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.main import app
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import get_db
from app.modules.users import User
from app.modules.conversations.models import Conversations, Message  # noqa: F401

load_dotenv()


@pytest_asyncio.fixture
async def db_session():
    test_database_url = os.getenv("TEST_DATABASE_URL")
    if not test_database_url:
        pytest.fail(
            "TEST_DATABASE_URL must be set to run API tests.",
            pytrace=False,
        )

    test_engine = create_async_engine(test_database_url)
    test_session_local = async_sessionmaker(
        bind=test_engine,
        expire_on_commit=False,
    )

    try:
        async with test_engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)

        async with test_session_local() as session:
            yield session
    finally:
        await test_engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()