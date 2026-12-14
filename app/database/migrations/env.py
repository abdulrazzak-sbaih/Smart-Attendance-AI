"""Alembic environment for programmatic startup and CLI migrations."""

from alembic import context

from app.core.config import load_config
from app.database.connection import Database
from app.database.models import Base


def run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(url="sqlite://", target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    supplied_connection = context.config.attributes.get("connection")
    if supplied_connection is not None:
        run_migrations(supplied_connection)
    else:
        database = Database(load_config().database_path)
        try:
            with database.engine.begin() as connection:
                run_migrations(connection)
        finally:
            database.close()
