from logging.config import fileConfig
from urllib.parse import urlsplit, urlunsplit

from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import URL

from app.config import get_settings
from app.database import Base
from app import models  # noqa: F401 - register all ORM models

config = context.config
settings = get_settings()


def migration_url() -> str:
    """Return a synchronous psycopg URL without manually parsing credentials."""
    configured = settings.DIRECT_URL or settings.DATABASE_URL_SYNC or settings.DATABASE_URL
    parsed = urlsplit(configured)
    if parsed.scheme not in {"postgresql+psycopg", "postgresql"}:
        return configured
    return URL.create(
        "postgresql+psycopg",
        username=parsed.username,
        password=parsed.password,
        host=parsed.hostname,
        port=parsed.port,
        database=parsed.path.lstrip("/"),
        query=dict(__import__("urllib.parse", fromlist=["parse_qsl"]).parse_qsl(parsed.query)),
    ).render_as_string(hide_password=False)


config.set_main_option("sqlalchemy.url", migration_url().replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        config.get_main_option("sqlalchemy.url"),
        poolclass=pool.NullPool,
        connect_args={"sslmode": "require", "connect_timeout": 10},
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
