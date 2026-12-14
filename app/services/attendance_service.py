"""Manual attendance and review. No camera access and no implicit absence."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import aliased

from app.core.errors import AccessDenied, ServiceError
from app.core.security import utcnow
from app.database.models import (
    AttendanceChange,
    AttendanceRecord,
    AttendanceReview,
    AttendanceSession,
    Course,
    Department,
    Enrollment,
    Lecture,
    Student,
    User,
)
from app.services.audit import record_event
from app.services.base import SecuredService

STATES = ("present", "late", "excused", "absent")


@dataclass(frozen=True, slots=True)
class ReviewNotice:
    """Future input carries an opaque deduplication key and no subject or biometric data."""

    event_id: UUID
    kind: str


def authorize_notice(session, actor, lecture, notice):
    """No live adapter is installed. Tests substitute an isolated synthetic producer."""
    raise AccessDenied("att_no_feed")


def require_id(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ServiceError("invalid_input")
    return value


def reason_text(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 500:
        raise ServiceError("att_reason_required")
    return value.strip()


def validate_time(value):
    if type(value) is not time or value.tzinfo is not None:
        raise ServiceError("invalid_times")
    return value.replace(microsecond=0)


def attendance_context(session, user, lecture_id):
    lecture = SecuredService.get(session, Lecture, require_id(lecture_id))
    course = session.get(Course, lecture.course_id)
    if user.role != "administrator" and (
        course.instructor_id != user.id or lecture.instructor_id != user.id
    ):
        raise AccessDenied("permission_denied")
    return lecture, course, session.get(AttendanceSession, lecture.id)


def current_session(session, actor, lecture_id, *, allow_closed=False):
    lecture, course, register = attendance_context(session, actor, lecture_id)
    if not register or (register.closed_at and not allow_closed):
        raise ServiceError("att_closed")
    if lecture.status == "cancelled":
        raise ServiceError("att_invalid_lecture")
    return lecture, course, register


def require_enrolled(session, course, student_id):
    student = session.get(Student, require_id(student_id))
    if (
        not student
        or student.archived
        or student.status != "active"
        or not course.active
        or not session.get(Department, course.department_id).active
        or not session.get(Department, student.department_id).active
        or not session.scalar(
            select(Enrollment.id).where(
                Enrollment.course_id == course.id,
                Enrollment.student_id == student_id,
                Enrollment.active.is_(True),
            )
        )
    ):
        raise ServiceError("att_not_enrolled")


def available(session, lecture_id, student_id, except_review=None):
    record = session.scalar(
        select(AttendanceRecord.id).where(
            AttendanceRecord.lecture_id == lecture_id, AttendanceRecord.student_id == student_id
        )
    )
    pending = select(AttendanceReview.id).where(
        AttendanceReview.lecture_id == lecture_id,
        AttendanceReview.student_id == student_id,
        AttendanceReview.decision == "pending",
    )
    if except_review:
        pending = pending.where(AttendanceReview.id != except_review)
    if record or session.scalar(pending):
        raise ServiceError("att_duplicate")


def store_change(session, actor, row, action, reason=""):
    session.flush()
    session.add(
        AttendanceChange(
            record_id=row.id,
            version=row.version,
            source=row.source,
            status=row.status,
            changed_by=actor.id,
            changed_at=row.updated_at,
            attendance_time=row.attendance_time,
            reason=reason,
        )
    )
    record_event(
        session,
        actor.id,
        "attendance." + action,
        "attendance",
        row.id,
        student_id=row.student_id,
        status=row.status,
        lecture_id=row.lecture_id,
        version=row.version,
    )
    return row.id


def new_record(session, actor, lecture_id, student_id, status, when, source, reason=""):
    if status not in STATES:
        raise ServiceError("invalid_input")
    now = utcnow()
    row = AttendanceRecord(
        lecture_id=lecture_id,
        student_id=student_id,
        status=status,
        attendance_time=when if status in ("present", "late") else None,
        created_at=now,
        updated_at=now,
        source=source,
        responsible_id=actor.id,
        version=1,
    )
    session.add(row)
    return store_change(session, actor, row, "created", reason)


class AttendanceService(SecuredService):
    def lectures(self):
        with self.operation("attendance.list") as (session, actor):
            query = (
                select(Lecture, Course.code, AttendanceSession)
                .select_from(Lecture)
                .join(Course, Course.id == Lecture.course_id)
                .outerjoin(AttendanceSession, AttendanceSession.lecture_id == Lecture.id)
                .where(Lecture.status != "cancelled")
            )
            if actor.role != "administrator":
                query = query.where(
                    Course.instructor_id == actor.id, Lecture.instructor_id == actor.id
                )
            return [
                dict(
                    id=lecture.id,
                    course_id=lecture.course_id,
                    course=code,
                    date=lecture.lecture_date,
                    start=lecture.start_time,
                    end=lecture.end_time,
                    room=lecture.classroom,
                    session=("closed" if a.closed_at else "open") if a else "unopened",
                )
                for lecture, code, a in session.execute(
                    query.order_by(
                        Lecture.lecture_date.desc(), Lecture.start_time.desc(), Lecture.id.desc()
                    )
                )
            ]

    def open_session(self, lecture_id, *, grace_minutes=10, count_excused=False):
        with self.operation("attendance.open", write=True) as (session, actor):
            lecture, course, existing = attendance_context(session, actor, lecture_id)
            if existing:
                raise ServiceError("att_already_opened")
            if (
                type(grace_minutes) is not int
                or not 0 <= grace_minutes <= 180
                or type(count_excused) is not bool
            ):
                raise ServiceError("invalid_input")
            if (
                lecture.status != "scheduled"
                or not course.active
                or not session.get(Department, course.department_id).active
                or course.instructor_id != lecture.instructor_id
            ):
                raise ServiceError("att_invalid_lecture")
            session.add(
                AttendanceSession(
                    lecture_id=lecture_id,
                    opened_at=utcnow(),
                    opened_by=actor.id,
                    grace_minutes=grace_minutes,
                    count_excused=count_excused,
                )
            )
            record_event(
                session,
                actor.id,
                "attendance.opened",
                "lecture",
                lecture_id,
                course_id=course.id,
                grace_minutes=grace_minutes,
                count_excused=count_excused,
            )
            return lecture_id

    def close_session(self, lecture_id):
        with self.operation("attendance.close", write=True) as (session, actor):
            _, _, register = current_session(session, actor, lecture_id)
            register.closed_at, register.closed_by = utcnow(), actor.id
            record_event(session, actor.id, "attendance.closed", "lecture", lecture_id)

    def roster(self, lecture_id):
        """Current active students plus retained historical marks and open cases."""
        with self.operation("attendance.roster") as (session, actor):
            _, course, register = attendance_context(session, actor, lecture_id)
            mark, review = AttendanceRecord, AttendanceReview
            query = (
                select(Student, Enrollment.active, Department.active, mark, review, User.username)
                .select_from(Student)
                .join(Department, Department.id == Student.department_id)
                .outerjoin(
                    Enrollment,
                    (Enrollment.student_id == Student.id) & (Enrollment.course_id == course.id),
                )
                .outerjoin(mark, (mark.student_id == Student.id) & (mark.lecture_id == lecture_id))
                .outerjoin(
                    review,
                    (review.student_id == Student.id)
                    & (review.lecture_id == lecture_id)
                    & (review.decision == "pending"),
                )
                .outerjoin(User, User.id == mark.responsible_id)
                .where(
                    or_(Enrollment.active.is_(True), mark.id.is_not(None), review.id.is_not(None))
                )
                .order_by(Student.name_key, Student.id)
            )
            active = course.active and session.get(Department, course.department_id).active
            rows = []
            for student, enrolled, dept, row, case, operator in session.execute(query):
                rows.append(
                    dict(
                        student_id=student.id,
                        number=student.student_number,
                        name=student.full_name,
                        eligible=bool(
                            active
                            and enrolled
                            and dept
                            and not student.archived
                            and student.status == "active"
                        ),
                        record_id=row.id if row else None,
                        version=row.version if row else None,
                        status=row.status if row else ("pending" if case else "unmarked"),
                        attendance_time=row.attendance_time if row else None,
                        source=row.source if row else None,
                        operator=operator,
                    )
                )
            return dict(
                rows=rows,
                opened=bool(register),
                closed=bool(register and register.closed_at),
                grace_minutes=register.grace_minutes if register else 10,
                count_excused=register.count_excused if register else False,
            )

    def check_in(self, lecture_id, student_id, status="auto", *, attendance_time=None):
        with self.operation("attendance.check_in", write=True) as (session, actor):
            lecture, course, register = current_session(session, actor, lecture_id)
            require_enrolled(session, course, student_id)
            available(session, lecture_id, student_id)
            when = validate_time(
                attendance_time if attendance_time is not None else datetime.now().time()
            )
            if status == "auto":
                start = datetime.combine(lecture.lecture_date, lecture.start_time)
                delta = datetime.combine(lecture.lecture_date, when) - start
                status = "late" if delta > timedelta(minutes=register.grace_minutes) else "present"
            return new_record(session, actor, lecture_id, student_id, status, when, "manual")

    def correct(self, record_id, version, status, reason, *, attendance_time=None):
        if status not in STATES:
            raise ServiceError("invalid_input")
        return self._amend(record_id, version, status, reason, attendance_time)

    def void(self, record_id, version, reason):
        return self._amend(record_id, version, "voided", reason, None)

    def _amend(self, record_id, version, status, reason, attendance_time):
        with self.operation("attendance.amend", write=True) as (session, actor):
            row = self.get(session, AttendanceRecord, require_id(record_id))
            _, course, _ = current_session(session, actor, row.lecture_id, allow_closed=True)
            if row.version != require_id(version):
                raise ServiceError("att_stale")
            reason = reason_text(reason)
            if status != "voided":
                require_enrolled(session, course, row.student_id)
            when = None
            if status in ("present", "late"):
                when = validate_time(
                    attendance_time
                    if attendance_time is not None
                    else row.attendance_time or datetime.now().time()
                )
            if row.status == status and row.attendance_time == when:
                raise ServiceError("att_no_change")
            row.status, row.attendance_time, row.source = status, when, "correction"
            row.version += 1
            row.updated_at, row.responsible_id = utcnow(), actor.id
            return store_change(
                session, actor, row, "deleted" if status == "voided" else "updated", reason
            )

    def history(self, record_id):
        with self.operation("attendance.history") as (session, actor):
            row = self.get(session, AttendanceRecord, require_id(record_id))
            attendance_context(session, actor, row.lecture_id)
            return [
                dict(
                    version=h.version,
                    status=h.status,
                    source=h.source,
                    reason=h.reason,
                    changed_at=h.changed_at,
                    operator=operator,
                    attendance_time=h.attendance_time,
                )
                for h, operator in session.execute(
                    select(AttendanceChange, User.username)
                    .join(User)
                    .where(AttendanceChange.record_id == row.id)
                    .order_by(AttendanceChange.version.desc())
                )
            ]

    def request_review(self, lecture_id, student_id, proposed="present", *, attendance_time=None):
        with self.operation("attendance.flag", write=True) as (session, actor):
            _, course, _ = current_session(session, actor, lecture_id)
            require_enrolled(session, course, student_id)
            available(session, lecture_id, student_id)
            if proposed not in STATES:
                raise ServiceError("invalid_input")
            when = validate_time(
                attendance_time if attendance_time is not None else datetime.now().time()
            )
            return self._queue(session, actor, lecture_id, student_id, "manual", proposed, when)

    def submit_notice(self, lecture_id, notice):
        """Future transport boundary. Even a recognized notice never identifies a student."""
        with self.operation("attendance.notice", write=True, admin=True) as (session, actor):
            lecture, _, _ = current_session(session, actor, lecture_id)
            if (
                type(notice) is not ReviewNotice
                or type(notice.event_id) is not UUID
                or notice.kind not in ("recognized", "unknown", "uncertain")
            ):
                raise ServiceError("invalid_input")
            authorize_notice(session, actor, lecture, notice)
            return self._queue(
                session, actor, lecture_id, None, notice.kind, None, None, str(notice.event_id)
            )

    @staticmethod
    def _queue(session, actor, lecture_id, student_id, kind, proposed, when, event_id=None):
        case = AttendanceReview(
            lecture_id=lecture_id,
            student_id=student_id,
            kind=kind,
            event_id=event_id,
            proposed=proposed,
            attendance_time=when,
            created_at=utcnow(),
            created_by=actor.id,
            decision="pending",
            reason="",
        )
        session.add(case)
        session.flush()
        record_event(
            session,
            actor.id,
            "review.created",
            "attendance_review",
            case.id,
            lecture_id=lecture_id,
            status="pending",
        )
        return case.id

    def reviews(self, lecture_id):
        with self.operation("attendance.reviews") as (session, actor):
            attendance_context(session, actor, lecture_id)
            case = AttendanceReview
            operator = aliased(User)
            query = (
                select(case, Student, User.username, operator.username, AttendanceRecord.student_id)
                .select_from(case)
                .outerjoin(Student, Student.id == case.student_id)
                .join(User, User.id == case.created_by)
                .outerjoin(operator, operator.id == case.decided_by)
                .outerjoin(AttendanceRecord, AttendanceRecord.id == case.record_id)
                .where(case.lecture_id == lecture_id)
                .order_by((case.decision == "pending").desc(), case.id.desc())
            )
            return [
                dict(
                    id=r.id,
                    student_id=r.student_id,
                    kind=r.kind,
                    name=s.full_name if s else "",
                    number=s.student_number if s else "",
                    proposed=r.proposed,
                    attendance_time=r.attendance_time,
                    decision=r.decision,
                    created_at=r.created_at,
                    creator=creator,
                    decided_at=r.decided_at,
                    operator=by,
                    reason=r.reason,
                    record_id=r.record_id,
                    resolved_student_id=resolved,
                )
                for r, s, creator, by, resolved in session.execute(query)
            ]

    def decide(
        self, review_id, decision, *, student_id=None, status=None, reason="", attendance_time=None
    ):
        with self.operation("attendance.review", write=True) as (session, actor):
            case = self.get(session, AttendanceReview, require_id(review_id))
            _, course, _ = current_session(session, actor, case.lecture_id, allow_closed=True)
            if case.decision != "pending":
                raise ServiceError("att_stale")
            if decision not in ("confirmed", "corrected", "rejected"):
                raise ServiceError("invalid_input")
            if decision != "confirmed" or reason:
                reason = reason_text(reason)
            if decision == "confirmed":
                if (
                    case.student_id is None
                    or student_id is not None
                    or status is not None
                    or attendance_time is not None
                ):
                    raise ServiceError("att_assign")
                student_id, status, attendance_time = (
                    case.student_id,
                    case.proposed,
                    case.attendance_time,
                )
            if decision != "rejected":
                require_enrolled(session, course, student_id)
                available(session, case.lecture_id, student_id, case.id)
                when = validate_time(
                    attendance_time
                    if attendance_time is not None
                    else case.attendance_time or datetime.now().time()
                )
                case.record_id = new_record(
                    session, actor, case.lecture_id, student_id, status, when, "review", reason
                )
            case.decision, case.reason = decision, reason
            case.decided_at, case.decided_by = utcnow(), actor.id
            record_event(
                session,
                actor.id,
                "review." + decision,
                "attendance_review",
                case.id,
                status=decision,
                lecture_id=case.lecture_id,
                record_id=case.record_id,
            )
            return case.record_id
