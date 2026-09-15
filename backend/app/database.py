"""Async SQLAlchemy database session for the PostgreSQL application runtime."""
import asyncio
import sys
from urllib.parse import parse_qsl, urlsplit

if sys.platform == "win32":
    # psycopg async requires SelectorEventLoop on Windows. This module is
    # imported by app.main before Uvicorn serves requests, including the CLI path.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

settings = get_settings()
configured_url = settings.DATABASE_URL.strip()
if not configured_url:
    raise RuntimeError("DATABASE_URL must be configured for the application runtime")

parsed = urlsplit(configured_url)
if parsed.scheme not in {"postgresql+psycopg", "sqlite+aiosqlite"}:
    raise RuntimeError("DATABASE_URL must use postgresql+psycopg for production or sqlite+aiosqlite for explicit tests")

# Parse and rebuild through SQLAlchemy's URL object so credentials, host, and
# query parameters cannot be confused by URL formatting.
database_url = (
    URL.create(
        "postgresql+psycopg",
        username=parsed.username,
        password=parsed.password,
        host=parsed.hostname,
        port=parsed.port,
        database=parsed.path.lstrip("/"),
        query=dict(parse_qsl(parsed.query)),
    )
    if parsed.scheme == "postgresql+psycopg"
    else configured_url
)

engine = create_async_engine(
    database_url,
    echo=False,
    pool_pre_ping=True,
    connect_args=(
        {"sslmode": "require", "connect_timeout": 10}
        if parsed.scheme == "postgresql+psycopg"
        else {"check_same_thread": False}
    ),
)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Production schema changes are managed by Alembic, not startup DDL.

    SQLite runtimes (automated tests / demo E2E) have no Alembic stack, so
    they create the schema directly from the models.
    """
    if configured_url.startswith("sqlite+aiosqlite"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    return None
