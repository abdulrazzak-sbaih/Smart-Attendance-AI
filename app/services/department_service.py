from sqlalchemy import select

from app.biometrics.invalidation import invalidate
from app.core.errors import ServiceError
from app.core.security import required
from app.database.models import Course, Department, Student
from app.services.audit import record_event
from app.services.base import SecuredService


class DepartmentService(SecuredService):
    def list(self) -> list[dict]:
        with self.operation("departments.view", admin=True) as (session, _):
            return [
                dict(id=r.id, name=r.name, active=r.active)
                for r in session.scalars(select(Department).order_by(Department.name_key))
            ]

    def save(self, name: str, active: bool = True, identifier: int | None = None) -> int:
        with self.operation("departments.manage", admin=True, write=True) as (session, actor):
            if type(active) is not bool:
                raise ServiceError("invalid_input")
            row = self.get(session, Department, identifier) if identifier else Department()
            row.name = required(name)
            row.name_key, row.active = row.name.casefold(), active
            session.add(row)
            session.flush()
            record_event(
                session,
                actor.id,
                "department.updated" if identifier else "department.created",
                "department",
                row.id,
            )
            saved_id = row.id
        if identifier and not active:
            invalidate(self.database.path)
        return saved_id

    def delete(self, identifier: int) -> None:
        with self.operation("departments.delete", admin=True, write=True) as (session, actor):
            row = self.get(session, Department, identifier)
            # Protect all historical links, which is stronger than active-only protection.
            if session.scalar(
                select(Student.id).where(Student.department_id == identifier).limit(1)
            ) or session.scalar(
                select(Course.id).where(Course.department_id == identifier).limit(1)
            ):
                raise ServiceError("has_dependencies")
            session.delete(row)
            record_event(session, actor.id, "department.deleted", "department", identifier)
