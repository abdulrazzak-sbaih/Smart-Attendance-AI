from sqlalchemy import func, select

from app.biometrics.invalidation import invalidate
from app.core.errors import ServiceError
from app.core.security import hash_password, required, username_key, utcnow
from app.database.models import Course, User
from app.services.audit import record_event
from app.services.base import SecuredService


class UserService(SecuredService):
    def revoke_sessions(self, identifier: int) -> None:
        with self.operation("accounts.revoke", admin=True, write=True) as (session, actor):
            row = self.get(session, User, identifier)
            row.password_version += 1
            row.updated_at = utcnow()
            record_event(session, actor.id, "sessions.revoked", "user", row.id)
        invalidate(self.database.path)

    def list(self) -> list[dict]:
        with self.operation("accounts.view", admin=True) as (session, _):
            return [
                dict(
                    id=u.id,
                    username=u.username,
                    full_name=u.full_name,
                    role=u.role,
                    active=u.active,
                    created_at=u.created_at,
                )
                for u in session.scalars(select(User).order_by(User.username))
            ]

    def save(
        self,
        *,
        username: str,
        full_name: str,
        role: str = "instructor",
        active: bool = True,
        password: str | None = None,
        identifier: int | None = None,
    ) -> int:
        with self.operation("accounts.manage", admin=True, write=True) as (session, actor):
            if role not in {"administrator", "instructor"} or type(active) is not bool:
                raise ServiceError("invalid_input")
            row = self.get(session, User, identifier) if identifier else User(created_at=utcnow())
            if identifier and row.role == "instructor" and role != row.role:
                if session.scalar(select(Course.id).where(Course.instructor_id == identifier)):
                    raise ServiceError("assigned_instructor")
            if (
                identifier
                and row.role == "administrator"
                and row.active
                and (not active or role != row.role)
            ):
                count = session.scalar(
                    select(func.count(User.id)).where(
                        User.role == "administrator", User.active.is_(True)
                    )
                )
                if count <= 1:
                    raise ServiceError("last_administrator")
            if identifier and (row.active != active or row.role != role):
                row.password_version += 1
            row.username, row.full_name = username_key(username), required(full_name)
            row.role, row.active, row.updated_at = role, active, utcnow()
            if not identifier:
                row.password_hash = hash_password(password or "")
                session.add(row)
            elif password:
                raise ServiceError("use_change_password")
            session.flush()
            record_event(
                session,
                actor.id,
                "account.updated" if identifier else "account.created",
                "user",
                row.id,
                role=role,
                status="active" if active else "inactive",
            )
            saved_id = row.id
        if identifier:
            invalidate(self.database.path)
        return saved_id
