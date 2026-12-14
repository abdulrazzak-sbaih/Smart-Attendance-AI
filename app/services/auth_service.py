"""Local accounts, persistent login lockouts and revocable in-memory sessions."""

import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import RLock

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.biometrics.invalidation import invalidate
from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.core.security import HASHER, hash_password, required, username_key, utcnow, verify_password
from app.database.connection import Database
from app.database.models import User
from app.services.audit import record_event


@dataclass(frozen=True)
class SessionHandle:
    token: str = field(repr=False)


@dataclass
class SessionState:
    user_id: int
    version: int
    created_at: datetime
    last_seen: datetime


@dataclass(frozen=True)
class Principal:
    id: int
    username: str
    full_name: str
    role: str


class AuthService:
    IDLE_TIMEOUT = timedelta(minutes=30)
    ABSOLUTE_TIMEOUT = timedelta(hours=8)
    LOCKOUT = timedelta(minutes=5)

    def __init__(self, database: Database) -> None:
        self.database = database
        self._sessions: dict[str, SessionState] = {}
        self._lock = RLock()
        self._dummy_hash = hash_password(secrets.token_urlsafe(24))

    def needs_setup(self) -> bool:
        with self.database.session() as session:
            return session.scalar(select(func.count(User.id))) == 0

    def setup_administrator(self, username: str, full_name: str, password: str) -> None:
        key, name, encoded = username_key(username), required(full_name), hash_password(password)
        with self.database.write_session() as session:
            if session.scalar(select(func.count(User.id))):
                raise ServiceError("setup_completed")
            now = utcnow()
            user = User(
                username=key,
                full_name=name,
                password_hash=encoded,
                role="administrator",
                active=True,
                created_at=now,
                updated_at=now,
            )
            session.add(user)
            session.flush()
            record_event(session, user.id, "account.created", "user", user.id, role=user.role)

    def login(self, username: str, password: str) -> SessionHandle:
        try:
            key = username_key(username)
        except ServiceError:
            key = ""  # Still perform dummy password verification and record failure.
        accepted = False
        with self.database.write_session() as session:
            user = session.scalar(select(User).where(User.username == key))
            now = utcnow()
            valid = verify_password(user.password_hash if user else self._dummy_hash, password)
            locked = bool(user and user.locked_until and user.locked_until > now)
            if user and valid and user.active and not locked:
                if HASHER.check_needs_rehash(user.password_hash):
                    user.password_hash = hash_password(password)
                user.failed_attempts = 0
                user.locked_until = None
                accepted = True
                record_event(session, user.id, "login.success", "user", user.id)
                state = SessionState(user.id, user.password_version, now, now)
            else:
                if user and user.active and not locked:
                    if user.locked_until and user.locked_until <= now:
                        user.failed_attempts = 0
                    user.failed_attempts += 1
                    if user.failed_attempts >= 5:
                        user.locked_until = now + self.LOCKOUT
                record_event(
                    session,
                    user.id if user else None,
                    "login.failed",
                    "user",
                    user.id if user else None,
                    reason="invalid_credentials",
                )
        if not accepted:
            raise ServiceError("invalid_credentials")
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = state
        return SessionHandle(token)

    def require(
        self,
        handle: SessionHandle | None,
        session: Session,
        admin: bool = False,
        *,
        refresh: bool = True,
    ) -> User:
        with self._lock:
            state = self._sessions.get(handle.token) if handle else None
            now = utcnow()
            if (
                not state
                or now - state.last_seen >= self.IDLE_TIMEOUT
                or now - state.created_at >= self.ABSOLUTE_TIMEOUT
            ):
                if handle:
                    self._sessions.pop(handle.token, None)
                raise SessionExpired()
            user = session.get(User, state.user_id)
            if not user or not user.active or user.password_version != state.version:
                self._sessions.pop(handle.token, None)
                raise SessionExpired()
            if admin and user.role != "administrator":
                raise AccessDenied("permission_denied")
            if refresh:
                state.last_seen = now
            return user

    def current(self, handle: SessionHandle) -> Principal:
        with self.database.session() as session:
            user = self.require(handle, session)
            return Principal(user.id, user.username, user.full_name, user.role)

    def is_valid(self, handle: SessionHandle) -> bool:
        """Periodic checks must not refresh idle time."""
        with self._lock:
            state = self._sessions.get(handle.token)
            if not state:
                return False
            last_seen = state.last_seen
            try:
                self.current(handle)
                state.last_seen = last_seen
                return True
            except SessionExpired:
                return False

    def actor_id(self, handle: SessionHandle | None) -> int | None:
        with self._lock:
            state = self._sessions.get(handle.token) if handle else None
            return state.user_id if state else None

    def logout(self, handle: SessionHandle) -> None:
        with self._lock:
            state = self._sessions.pop(handle.token, None)
        if state:
            invalidate(self.database.path)
            with self.database.write_session() as session:
                record_event(session, state.user_id, "logout", "user", state.user_id)

    def change_password(self, handle: SessionHandle, old: str, new: str) -> None:
        encoded = hash_password(new)
        rejected = False
        with self.database.write_session() as session:
            user = self.require(handle, session)
            if not verify_password(user.password_hash, old):
                rejected = True
                record_event(session, user.id, "password.failed", "user", user.id)
            else:
                user.password_hash = encoded
                user.password_version += 1
                user.updated_at = utcnow()
                record_event(session, user.id, "password.changed", "user", user.id)
        if rejected:
            raise ServiceError("invalid_credentials")
        with self._lock:
            self._sessions = {k: v for k, v in self._sessions.items() if v.user_id != user.id}
        invalidate(self.database.path)
