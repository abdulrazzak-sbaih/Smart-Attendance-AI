from sqlalchemy import func, select

from app.database.models import AttendanceSession, Course, Enrollment, Lecture, Student
from app.services.base import SecuredService
from app.services.dashboard_service import Activity, DashboardSnapshot
from app.services.report_service import ReportFilter, counted, projection, total


class UniversityDashboardService(SecuredService):
    def snapshot(self) -> DashboardSnapshot:
        with self.operation("dashboard.view") as (session, user):
            courses = select(func.count(Course.id)).where(Course.active.is_(True))
            students = select(func.count(Student.id)).where(Student.archived.is_(False))
            if user.role != "administrator":
                courses = courses.where(Course.instructor_id == user.id)
                students = students.where(
                    Student.id.in_(
                        select(Enrollment.student_id)
                        .join(Course)
                        .where(Course.instructor_id == user.id)
                    )
                )
            latest = (
                select(Course.code)
                .select_from(AttendanceSession)
                .join(Lecture, Lecture.id == AttendanceSession.lecture_id)
                .join(Course, Course.id == Lecture.course_id)
            )
            if user.role != "administrator":
                latest = latest.where(
                    Course.instructor_id == user.id, Lecture.instructor_id == user.id
                )
            d = projection(ReportFilter(), user).c
            registered = total(counted(d))
            present, late, pending, denominator = session.execute(
                select(
                    total(d.status == "present"),
                    total(d.status == "late"),
                    total(d.status == "pending"),
                    registered,
                )
            ).one()
            rates = session.execute(
                select(
                    d.date,
                    100.0 * total(d.status.in_(("present", "late"))) / func.nullif(registered, 0),
                )
                .group_by(d.date)
                .having(registered > 0)
                .order_by(d.date.desc())
                .limit(5)
            ).all()[::-1]
            visits = session.execute(
                select(d.number, d.name, d.course, d.attendance_time, d.status)
                .where(d.status.in_(("present", "late")))
                .order_by(d.date.desc(), d.attendance_time.desc(), d.event_id.desc())
                .limit(12)
            )
            return DashboardSnapshot(
                total_students=session.scalar(students) or 0,
                active_courses=session.scalar(courses) or 0,
                lecture=session.scalar(
                    latest.order_by(AttendanceSession.opened_at.desc()).limit(1)
                ),
                present=present or 0,
                late=late or 0,
                pending_reviews=pending or 0,
                roster_size=denominator or 0,
                weekly_rates=tuple(round(rate) for _, rate in rates),
                rate_labels=tuple(day.strftime("%d/%m") for day, _ in rates),
                activities=tuple(
                    Activity(num, name, name, code, when.strftime("%H:%M"), state)
                    for num, name, code, when, state in visits
                    if when
                ),
            )
