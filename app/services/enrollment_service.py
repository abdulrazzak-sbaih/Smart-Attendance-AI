from sqlalchemy import select

from app.core.errors import ServiceError
from app.core.security import utcnow
from app.database.models import Course, Department, Enrollment, Student
from app.services.audit import record_event
from app.services.base import SecuredService


class EnrollmentService(SecuredService):
    def list(self, course_id: int | None = None, student_id: int | None = None) -> list[dict]:
        with self.operation("enrollments.view") as (session, user):
            query = (
                select(Enrollment, Student.student_number, Student.full_name, Course.code)
                .join(Student)
                .join(Course)
            )
            if user.role != "administrator":
                query = query.where(Course.instructor_id == user.id)
            if course_id:
                self.course_access(session, user, course_id)
                query = query.where(Enrollment.course_id == course_id)
            if student_id:
                query = query.where(Enrollment.student_id == student_id)
            return [
                dict(
                    id=r.id,
                    student_id=r.student_id,
                    student_number=number,
                    student=name,
                    course_id=r.course_id,
                    course=code,
                    active=r.active,
                    enrolled_at=r.enrolled_at,
                    updated_at=r.updated_at,
                    withdrawn_at=r.withdrawn_at,
                )
                for r, number, name, code in session.execute(
                    query.order_by(Enrollment.enrolled_at.desc())
                )
            ]

    def enroll(self, student_id: int, course_id: int) -> int:
        with self.operation("enrollments.manage", admin=True, write=True) as (session, actor):
            student, course = (
                self.get(session, Student, student_id),
                self.get(session, Course, course_id),
            )
            if (
                student.archived
                or student.status != "active"
                or not course.active
                or not session.get(Department, student.department_id).active
                or not session.get(Department, course.department_id).active
            ):
                raise ServiceError("inactive_dependency")
            row = session.scalar(
                select(Enrollment).where(
                    Enrollment.student_id == student_id, Enrollment.course_id == course_id
                )
            )
            if row and row.active:
                raise ServiceError("duplicate_enrollment")
            action = "enrollment.reactivated" if row else "enrollment.created"
            if row is None:
                row = Enrollment(student_id=student_id, course_id=course_id, enrolled_at=utcnow())
                session.add(row)
            row.active, row.withdrawn_at, row.updated_at = True, None, utcnow()
            session.flush()
            record_event(
                session,
                actor.id,
                action,
                "enrollment",
                row.id,
                course_id=course_id,
                student_id=student_id,
            )
            return row.id

    def remove(self, identifier: int) -> None:
        with self.operation("enrollments.remove", admin=True, write=True) as (session, actor):
            row = self.get(session, Enrollment, identifier)
            if not row.active:
                raise ServiceError("inactive_dependency")
            row.active, row.withdrawn_at, row.updated_at = False, utcnow(), utcnow()
            record_event(
                session,
                actor.id,
                "enrollment.removed",
                "enrollment",
                row.id,
                course_id=row.course_id,
                student_id=row.student_id,
            )
