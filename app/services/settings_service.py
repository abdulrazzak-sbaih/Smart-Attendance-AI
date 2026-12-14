"""Atomic persistence of non-sensitive UI preferences."""

from dataclasses import dataclass

from sqlalchemy import select

from app.core.errors import AccessDenied, SessionExpired
from app.database.connection import Database
from app.database.models import AppSettings, User
from app.services.audit import record_event
from app.services.auth_service import AuthService, SessionHandle


@dataclass(frozen=True)
class Preferences:
    language: str = "en"
    demo_mode: bool = False

    def __post_init__(self) -> None:
        if self.language not in {"en", "ar"}:
            raise ValueError("Unsupported interface language.")
        if not isinstance(self.demo_mode, bool):
            raise ValueError("Demo mode must be a boolean.")


class SettingsService:
    def __init__(
        self,
        database: Database,
        defaults: Preferences = Preferences(),
        auth: AuthService | None = None,
        handle: SessionHandle | None = None,
    ) -> None:
        self.database = database
        self.defaults = defaults
        self.auth, self.handle = auth, handle

    def load(self) -> Preferences:
        with self.database.session() as session:
            row = session.get(AppSettings, 1)
            return Preferences(row.language, row.demo_mode) if row else self.defaults

    def save(self, preferences: Preferences) -> None:
        try:
            with self.database.write_session() as session:
                actor = None
                # Before first-run setup, only non-sensitive display preferences exist.
                if session.scalar(select(User.id).limit(1)):
                    if self.auth is None:
                        raise SessionExpired()
                    actor = self.auth.require(self.handle, session, admin=True)
                row = session.get(AppSettings, 1)
                if row is None:
                    row = AppSettings(id=1)
                    session.add(row)
                row.language = preferences.language
                row.demo_mode = preferences.demo_mode
                if actor:
                    record_event(session, actor.id, "settings.updated", "settings", 1)
        except AccessDenied:
            with self.database.write_session() as session:
                actor_id = self.auth.actor_id(self.handle) if self.auth else None
                record_event(session, actor_id, "permission.denied", "settings")
            raise
