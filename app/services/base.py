"""Central permission and transaction boundary for administrative services."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AccessDenied, ServiceError
from app.database.models import Course, User
from app.services.audit import record_event
from app.services.auth_service import AuthService, SessionHandle


class SecuredService:
    def __init__(self, auth: AuthService, handle: SessionHandle | None) -> None:
        self.auth = auth
        self.handle = handle
        self.database = auth.database

    @contextmanager
    def operation(
        self, action: str, *, admin: bool = False, write: bool = False, refresh: bool = True
    ) -> Iterator[tuple[Session, User]]:
        try:
            factory = self.database.write_session if write else self.database.session
            with factory() as session:
                user = self.auth.require(self.handle, session, admin=admin, refresh=refresh)
                yield session, user
        except AccessDenied:
            with self.database.write_session() as audit_session:
                record_event(
                    audit_session,
                    self.auth.actor_id(self.handle),
                    "permission.denied",
                    "authorization",
                    reason=action,
                )
            raise
        except IntegrityError as error:
            raise ServiceError("duplicate_or_dependency") from error

    @staticmethod
    def get(session: Session, model, identifier: int):
        row = session.get(model, identifier)
        if row is None:
            raise ServiceError("not_found")
        return row

    def course_access(self, session: Session, user: User, course_id: int) -> Course:
        course = self.get(session, Course, course_id)
        if user.role != "administrator" and course.instructor_id != user.id:
            raise AccessDenied("permission_denied")
        return course
