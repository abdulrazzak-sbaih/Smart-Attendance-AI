from datetime import date, time

from sqlalchemy import or_, select

from app.core.errors import ServiceError
from app.core.security import required, utcnow
from app.database.models import AttendanceSession, Course, Department, Lecture, User
from app.services.audit import record_event
from app.services.base import SecuredService


class LectureService(SecuredService):
    def list(self, course_id: int | None = None) -> list[dict]:
        with self.operation("lectures.view") as (session, user):
            query = (
                select(Lecture, Course.code, User.full_name)
                .select_from(Lecture)
                .join(Course, Lecture.course_id == Course.id)
                .join(User, Lecture.instructor_id == User.id)
            )
            if user.role != "administrator":
                query = query.where(Course.instructor_id == user.id)
            if course_id:
                self.course_access(session, user, course_id)
                query = query.where(Lecture.course_id == course_id)
            return [
                dict(
                    id=r.id,
                    course_id=r.course_id,
                    course=code,
                    instructor_id=r.instructor_id,
                    instructor=name,
                    lecture_date=r.lecture_date,
                    start_time=r.start_time,
                    end_time=r.end_time,
                    classroom=r.classroom,
                    status=r.status,
                )
                for r, code, name in session.execute(
                    query.order_by(Lecture.lecture_date.desc(), Lecture.start_time)
                )
            ]

    def save(
        self,
        *,
        course_id: int,
        instructor_id: int,
        lecture_date: date,
        start_time: time,
        end_time: time,
        classroom: str,
        status: str = "scheduled",
        identifier: int | None = None,
    ) -> int:
        with self.operation("lectures.manage", write=True) as (session, actor):
            row = (
                self.get(session, Lecture, identifier)
                if identifier
                else Lecture(created_at=utcnow())
            )
            if identifier:
                self.course_access(session, actor, row.course_id)
            course = self.course_access(session, actor, course_id)
            instructor = self.get(session, User, instructor_id)
            if (
                not isinstance(lecture_date, date)
                or not isinstance(start_time, time)
                or not isinstance(end_time, time)
                or start_time.tzinfo
                or end_time.tzinfo
                or end_time <= start_time
            ):
                raise ServiceError("invalid_times")
            if status not in {"scheduled", "completed", "cancelled"}:
                raise ServiceError("invalid_input")
            if identifier and row.status == "completed" and status != "completed":
                raise ServiceError("completed_lecture")
            if identifier and (register := session.get(AttendanceSession, identifier)):
                if (
                    status == "cancelled"
                    or (status == "completed" and not register.closed_at)
                    or (
                        row.course_id,
                        row.instructor_id,
                        row.lecture_date,
                        row.start_time,
                        row.end_time,
                    )
                    != (course_id, instructor_id, lecture_date, start_time, end_time)
                ):
                    raise ServiceError("att_locked_lecture")
            if not course.active or not session.get(Department, course.department_id).active:
                raise ServiceError("inactive_dependency")
            if (
                not instructor.active
                or instructor.role != "instructor"
                or course.instructor_id != instructor_id
            ):
                raise ServiceError("invalid_instructor")
            room = required(classroom, 80)
            if status != "cancelled":
                conflict = select(Lecture.id).where(
                    Lecture.lecture_date == lecture_date,
                    Lecture.status != "cancelled",
                    Lecture.start_time < end_time,
                    Lecture.end_time > start_time,
                    or_(
                        Lecture.instructor_id == instructor_id,
                        Lecture.classroom_key == room.casefold(),
                        Lecture.course_id == course_id,
                    ),
                )
                if identifier:
                    conflict = conflict.where(Lecture.id != identifier)
                if session.scalar(conflict.limit(1)):
                    raise ServiceError("schedule_conflict")
            row.course_id, row.instructor_id, row.lecture_date = (
                course_id,
                instructor_id,
                lecture_date,
            )
            row.start_time, row.end_time, row.classroom, row.classroom_key = (
                start_time,
                end_time,
                room,
                room.casefold(),
            )
            row.status, row.updated_at = status, utcnow()
            session.add(row)
            session.flush()
            record_event(
                session,
                actor.id,
                "lecture.updated" if identifier else "lecture.created",
                "lecture",
                row.id,
                course_id=course_id,
            )
            return row.id

    def cancel(self, identifier: int) -> None:
        with self.operation("lectures.cancel", write=True) as (session, actor):
            row = self.get(session, Lecture, identifier)
            self.course_access(session, actor, row.course_id)
            if row.status == "completed":
                raise ServiceError("completed_lecture")
            if session.get(AttendanceSession, identifier):
                raise ServiceError("att_locked_lecture")
            row.status, row.updated_at = "cancelled", utcnow()
            record_event(session, actor.id, "lecture.cancelled", "lecture", row.id)
