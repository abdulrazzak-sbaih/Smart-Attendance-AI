"""Offline recovery for the trusted OS user; never exposed through the desktop UI.

Opening an existing SQLite file with mode=ro/rw prevents accidental database creation.
This module does not run application startup, migrations, or account provisioning.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.core.security import hash_password, utcnow
from app.database.connection import Database
from app.database.models import AuditEvent, User
from app.services.audit import record_event


class RecoveryError(Exception):
    """A safe, credential-free message for the local operator."""


@dataclass(frozen=True)
class AdministratorAccount:
    id: int
    username: str
    active: bool
    password_version: int


@contextmanager
def _existing_session(path: Path, *, write: bool = False) -> Iterator[Session]:
    path = path.expanduser().resolve()
    if not path.is_file():
        raise RecoveryError("Database not found. Use the application's existing data directory.")
    uri = path.as_uri() + ("?mode=rw" if write else "?mode=ro")
    engine = create_engine(
        "sqlite+pysqlite://",
        creator=lambda: sqlite3.connect(uri, uri=True, timeout=5),
        hide_parameters=True,
    )
    try:
        with engine.connect() as connection:
            # Same foreign-key and lock-wait rules as the application, without mkdir/migrate.
            Database._configure_sqlite(connection.connection.driver_connection, None)
            if not write:
                connection.exec_driver_sql("PRAGMA query_only=ON")
            connection.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
            with Session(bind=connection) as session:
                revisions = session.scalars(text("SELECT version_num FROM alembic_version")).all()
                if revisions not in (["0002"], ["0003"], ["0004"]):
                    raise RecoveryError(
                        "Unsupported database revision. Recovery will not migrate this database."
                    )
                # Fail before prompting if the audit schema is unavailable.
                session.execute(select(AuditEvent.id).limit(0))
                yield session
                if write:
                    session.flush()
                    connection.commit()
                # Read-only connections and all failures roll back when closed.
    finally:
        engine.dispose()


def list_administrators(path: Path) -> list[AdministratorAccount]:
    """Read only identifiers/status/version; never fetch password hashes for listing."""
    with _existing_session(path) as session:
        rows = session.execute(
            select(User.id, User.username, User.active, User.password_version)
            .where(User.role == "administrator")
            .order_by(User.username)
        )
        return [AdministratorAccount(*row) for row in rows]


def reset_administrator(path: Path, selected: AdministratorAccount, new_password: str) -> None:
    """Replace one existing administrator's credential and revoke its session version.

    Selection is rechecked under the write lock. A concurrent password reset, rename
    or role change requires a fresh selection instead of silently overwriting it.
    Activation, failed attempts and lockout expiry are deliberately preserved.
    """
    encoded = hash_password(new_password)
    with _existing_session(path, write=True) as session:
        user = session.get(User, selected.id)
        if (
            user is None
            or user.role != "administrator"
            or user.username != selected.username
            or user.password_version != selected.password_version
        ):
            raise RecoveryError("The selected account changed. Run recovery again and reselect it.")
        user.password_hash = encoded
        user.password_version += 1
        user.updated_at = utcnow()
        # No authenticated application actor exists during offline recovery.
        record_event(session, None, "password.recovered", "user", user.id, reason="local_recovery")
