from sqlalchemy import or_, select

from app.core.errors import ServiceError
from app.core.security import required, utcnow, year
from app.database.models import Course, Department, Enrollment, Lecture, User
from app.services.audit import record_event
from app.services.base import SecuredService


class CourseService(SecuredService):
    def list(
        self, search: str = "", department_id: int | None = None, academic_year: int | None = None
    ) -> list[dict]:
        with self.operation("courses.view") as (session, user):
            query = (
                select(Course, Department.name, User.full_name)
                .join(Department)
                .outerjoin(User, Course.instructor_id == User.id)
            )
            if user.role != "administrator":
                query = query.where(Course.instructor_id == user.id)
            if search.strip():
                query = query.where(
                    or_(
                        Course.name_key.contains(search.strip().casefold(), autoescape=True),
                        Course.code.contains(search.strip().upper(), autoescape=True),
                    )
                )
            if department_id:
                query = query.where(Course.department_id == department_id)
            if academic_year:
                query = query.where(Course.academic_year == academic_year)
            return [
                dict(
                    id=r.id,
                    code=r.code,
                    name=r.name,
                    department_id=r.department_id,
                    department=department,
                    academic_year=r.academic_year,
                    description=r.description,
                    instructor_id=r.instructor_id,
                    instructor=instructor or "",
                    active=r.active,
                )
                for r, department, instructor in session.execute(query.order_by(Course.code))
            ]

    def save(
        self,
        *,
        code: str,
        name: str,
        department_id: int,
        academic_year: int,
        instructor_id: int | None = None,
        description: str = "",
        active: bool = True,
        identifier: int | None = None,
    ) -> int:
        with self.operation("courses.manage", admin=True, write=True) as (session, actor):
            department = self.get(session, Department, department_id)
            if (
                type(active) is not bool
                or not isinstance(description, str)
                or len(description) > 2000
            ):
                raise ServiceError("invalid_input")
            if active and not department.active:
                raise ServiceError("inactive_dependency")
            if instructor_id:
                instructor = self.get(session, User, instructor_id)
                if instructor.role != "instructor" or not instructor.active:
                    raise ServiceError("invalid_instructor")
            row = (
                self.get(session, Course, identifier) if identifier else Course(created_at=utcnow())
            )
            if identifier and (row.instructor_id != instructor_id or not active):
                scheduled = session.scalar(
                    select(Lecture.id)
                    .where(Lecture.course_id == identifier, Lecture.status == "scheduled")
                    .limit(1)
                )
                if scheduled:
                    raise ServiceError("scheduled_assignment")
            row.code, row.name = required(code, 40).upper(), required(name)
            row.name_key, row.description = row.name.casefold(), description.strip()
            row.department_id, row.academic_year = department_id, year(academic_year)
            row.instructor_id, row.active, row.updated_at = instructor_id, active, utcnow()
            session.add(row)
            session.flush()
            record_event(
                session,
                actor.id,
                "course.updated" if identifier else "course.created",
                "course",
                row.id,
            )
            return row.id

    def delete(self, identifier: int) -> None:
        with self.operation("courses.delete", admin=True, write=True) as (session, actor):
            row = self.get(session, Course, identifier)
            if session.scalar(
                select(Enrollment.id).where(Enrollment.course_id == identifier).limit(1)
            ) or session.scalar(select(Lecture.id).where(Lecture.course_id == identifier).limit(1)):
                raise ServiceError("has_dependencies")
            session.delete(row)
            record_event(session, actor.id, "course.deleted", "course", identifier)
