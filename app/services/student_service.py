from sqlalchemy import or_, select

from app.biometrics.invalidation import invalidate
from app.core.errors import AccessDenied, ServiceError
from app.core.security import email_or_none, required, utcnow, year
from app.database.models import ConsentRecord, Course, Department, Enrollment, Student
from app.services.audit import record_event
from app.services.base import SecuredService
from app.services.biometric_service import delete_template


class StudentService(SecuredService):
    @staticmethod
    def _dto(row: Student, department: str) -> dict:
        return dict(
            id=row.id,
            student_number=row.student_number,
            full_name=row.full_name,
            email=row.email or "",
            department_id=row.department_id,
            department=department,
            academic_year=row.academic_year,
            status=row.status,
            archived=row.archived,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list(
        self,
        search: str = "",
        department_id: int | None = None,
        academic_year: int | None = None,
        include_archived: bool = False,
    ) -> list[dict]:
        with self.operation("students.view") as (session, user):
            query = select(Student, Department.name).join(Department)
            if user.role != "administrator":
                roster = (
                    select(Enrollment.student_id)
                    .join(Course)
                    .where(Course.instructor_id == user.id)
                )
                query = query.where(Student.id.in_(roster))
            if not include_archived:
                query = query.where(Student.archived.is_(False))
            if search.strip():
                query = query.where(
                    or_(
                        Student.name_key.contains(search.strip().casefold(), autoescape=True),
                        Student.student_number.contains(search.strip().upper(), autoescape=True),
                    )
                )
            if department_id:
                query = query.where(Student.department_id == department_id)
            if academic_year:
                query = query.where(Student.academic_year == academic_year)
            return [
                self._dto(row, department)
                for row, department in session.execute(query.order_by(Student.name_key))
            ]

    def details(self, identifier: int) -> dict:
        with self.operation("students.details") as (session, user):
            row = self.get(session, Student, identifier)
            if user.role != "administrator":
                link = session.scalar(
                    select(Enrollment.id)
                    .join(Course)
                    .where(Enrollment.student_id == identifier, Course.instructor_id == user.id)
                    .limit(1)
                )
                if link is None:
                    raise AccessDenied("permission_denied")
            return self._dto(row, session.get(Department, row.department_id).name)

    def save(
        self,
        *,
        student_number: str,
        full_name: str,
        department_id: int,
        academic_year: int,
        status: str = "active",
        email: str | None = None,
        identifier: int | None = None,
    ) -> int:
        with self.operation("students.manage", admin=True, write=True) as (session, actor):
            department = self.get(session, Department, department_id)
            row = (
                self.get(session, Student, identifier)
                if identifier
                else Student(created_at=utcnow(), archived=False)
            )
            if row.archived:
                raise ServiceError("archived_record")
            if status not in {"active", "inactive", "graduated"}:
                raise ServiceError("invalid_input")
            if status == "active" and not department.active:
                raise ServiceError("inactive_dependency")
            if identifier and (
                status != "active" or row.student_number != required(student_number, 40).upper()
            ):
                delete_template(session, actor, identifier, "student_status_or_number_changed")
            row.student_number, row.full_name = (
                required(student_number, 40).upper(),
                required(full_name),
            )
            row.name_key, row.email = row.full_name.casefold(), email_or_none(email)
            row.department_id, row.academic_year = department_id, year(academic_year)
            row.status, row.updated_at = status, utcnow()
            session.add(row)
            session.flush()
            record_event(
                session,
                actor.id,
                "student.updated" if identifier else "student.created",
                "student",
                row.id,
                fields=[
                    "student_number",
                    "full_name",
                    "email",
                    "department",
                    "academic_year",
                    "status",
                ],
            )
            saved_id = row.id
        if identifier:
            invalidate(self.database.path)
        return saved_id

    def delete(self, identifier: int, *, confirmed: bool = False) -> str:
        with self.operation("students.delete", admin=True, write=True) as (session, actor):
            if confirmed is not True:
                raise ServiceError("confirmation_required")
            row = self.get(session, Student, identifier)
            history = session.scalar(
                select(Enrollment.id).where(Enrollment.student_id == identifier).limit(1)
            ) or session.scalar(
                select(ConsentRecord.id).where(ConsentRecord.student_id == identifier).limit(1)
            )
            if history:
                delete_template(session, actor, identifier, "student_archived")
                row.archived, row.status, row.updated_at = True, "inactive", utcnow()
                for link in session.scalars(
                    select(Enrollment).where(
                        Enrollment.student_id == identifier, Enrollment.active.is_(True)
                    )
                ):
                    link.active, link.withdrawn_at, link.updated_at = False, utcnow(), utcnow()
                    record_event(
                        session,
                        actor.id,
                        "enrollment.removed",
                        "enrollment",
                        link.id,
                        reason="student_archived",
                    )
                action = "archived"
            else:
                session.delete(row)
                action = "deleted"
            record_event(session, actor.id, f"student.{action}", "student", identifier)
        if history:
            invalidate(self.database.path)
        return action
