"""Alembic environment: connects migrations to the app's settings and models."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app import models  # noqa: F401  (imported so Base.metadata knows every table)
from app.config import get_settings
from app.database import Base

config = context.config
if config.config_file_name is not None:
    # disable_existing_loggers=False keeps the app's own loggers working when
    # migrations run inside the API process at startup.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def run_migrations() -> None:
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
