import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./pytest_partflow.db"
os.environ["AI_PROVIDER"] = "demo"

import asyncio
from pathlib import Path
import pytest

from app.ai import factory
from app.database import Base, engine
from app.config import get_settings


@pytest.fixture(scope="session", autouse=True)
def database():
    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(setup())
    yield
    asyncio.run(engine.dispose())
    Path("pytest_partflow.db").unlink(missing_ok=True)


@pytest.fixture(autouse=True)
def reset_application_caches():
    get_settings.cache_clear()
    factory._cached_service = None
    yield
