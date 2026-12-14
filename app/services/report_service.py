"""Scoped attendance projections. Export always queries again under the current role."""

import csv
import io
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import case, func, literal, or_, select, union_all

from app.core.attendance_labels import REPORT_LABELS
from app.core.errors import ServiceError
from app.database.models import AttendanceRecord as Mark
from app.database.models import AttendanceReview as Review
from app.database.models import AttendanceSession as Register
from app.database.models import (
    Course,
    Lecture,
    Student,
    User,
)
from app.services.attendance_service import STATES, attendance_context, require_id
from app.services.audit import record_event
from app.services.base import SecuredService

DETAIL = (
    "number",
    "name",
    "course",
    "lecture",
    "date",
    "attendance_time",
    "status",
    "source",
    "operator",
)
SUMMARY = ("number", "name", "present", "late", "excused", "absent", "pending", "counted", "rate")


@dataclass(frozen=True)
class ReportFilter:
    course_id: int | None = None
    lecture_id: int | None = None
    student_id: int | None = None
    start: date | None = None
    end: date | None = None
    search: str = ""
    status: str | None = None
    summary: bool = False
    sort: str | None = None
    descending: bool = False


def projection(filters, actor):
    real = select(
        Mark.student_id,
        Mark.lecture_id,
        Mark.attendance_time,
        Mark.status,
        Mark.source,
        Mark.responsible_id,
        Mark.id,
    ).where(Mark.status != "voided")
    waiting = select(
        Review.student_id,
        Review.lecture_id,
        Review.attendance_time,
        literal("pending"),
        literal("review"),
        Review.created_by,
        Review.id,
    ).where(Review.decision == "pending")
    events = union_all(real, waiting).subquery()
    e = events.c
    query = (
        select(
            Student.student_number.label("number"),
            Student.full_name.label("name"),
            Course.code.label("course"),
            Lecture.id.label("lecture"),
            Lecture.lecture_date.label("date"),
            e.attendance_time,
            e.status,
            e.source,
            User.username.label("operator"),
            e.student_id,
            Register.count_excused,
            e.id.label("event_id"),
        )
        .select_from(events)
        .join(Lecture, Lecture.id == e.lecture_id)
        .join(Register, Register.lecture_id == Lecture.id)
        .join(Course, Course.id == Lecture.course_id)
        .join(User, User.id == e.responsible_id)
        .outerjoin(Student, Student.id == e.student_id)
    )
    if actor.role != "administrator":
        query = query.where(Course.instructor_id == actor.id, Lecture.instructor_id == actor.id)
    if filters.student_id is not None:
        query = query.where(Student.id == filters.student_id)
    if filters.lecture_id is not None:
        query = query.where(Lecture.id == filters.lecture_id)
    if filters.course_id is not None:
        query = query.where(Course.id == filters.course_id)
    if filters.start:
        query = query.where(Lecture.lecture_date >= filters.start)
    if filters.end:
        query = query.where(Lecture.lecture_date <= filters.end)
    if filters.status:
        query = query.where(e.status == filters.status)
    term = filters.search.strip()
    if term:
        query = query.where(
            or_(
                Student.name_key.contains(term.casefold(), autoescape=True),
                Student.student_number.contains(term.upper(), autoescape=True),
                Course.code.contains(term.upper(), autoescape=True),
                Course.name_key.contains(term.casefold(), autoescape=True),
            )
        )
    detail = query.subquery()
    if not filters.summary:
        return detail
    d = detail.c

    attended = total(d.status.in_(("present", "late")))
    included = total(counted(d))
    return (
        select(
            d.student_id,
            d.number,
            d.name,
            *(total(d.status == status).label(status) for status in (*STATES, "pending")),
            included.label("counted"),
            func.round(100.0 * attended / func.nullif(included, 0), 2).label("rate"),
        )
        .where(d.student_id.is_not(None))
        .group_by(d.student_id, d.number, d.name)
    ).subquery()


def total(condition):
    return func.sum(case((condition, 1), else_=0))


def counted(d):
    return or_(
        d.status.in_(("present", "late", "absent")),
        (d.status == "excused") & d.count_excused.is_(True),
    )


class ReportService(SecuredService):
    def _query(self, session, actor, filters):
        if type(filters) is not ReportFilter:
            raise ServiceError("invalid_input")
        f = filters
        for value in (f.course_id, f.student_id, f.lecture_id):
            if value is not None:
                require_id(value)
        if (
            type(f.summary) is not bool
            or type(f.descending) is not bool
            or not isinstance(f.search, str)
            or len(f.search) > 160
            or f.status not in (None, *STATES, "pending")
            or (f.summary and f.status is not None)
            or any(type(d) is not date for d in (f.start, f.end) if d is not None)
        ):
            raise ServiceError("invalid_input")
        if f.start and f.end and f.start > f.end:
            raise ServiceError("att_dates")
        if f.course_id is not None:
            self.course_access(session, actor, f.course_id)
        if f.lecture_id is not None:
            attendance_context(session, actor, f.lecture_id)
        cols = SUMMARY if f.summary else DETAIL
        order = f.sort if f.sort is not None else ("name" if f.summary else "date")
        if order not in cols:
            raise ServiceError("invalid_input")
        q = projection(f, actor)
        sort = q.c[order]
        stable = (q.c.student_id,) if f.summary else (q.c.lecture, q.c.student_id, q.c.event_id)
        stmt = select(*(q.c[col] for col in cols)).order_by(
            sort.desc() if f.descending else sort.asc(), *stable
        )
        return cols, stmt, q

    def page(self, filters=ReportFilter(), *, page=1, size=25):
        if (
            type(page) is not int
            or type(size) is not int
            or not 1 <= size <= 200
            or not 1 <= page <= 10**8
        ):
            raise ServiceError("invalid_input")
        with self.operation("reports.view") as (session, actor):
            cols, stmt, q = self._query(session, actor, filters)
            total = session.scalar(select(func.count()).select_from(q))
            rows = session.execute(stmt.limit(size).offset((page - 1) * size)).mappings()
            return dict(columns=cols, total=total, rows=[dict(r) for r in rows])

    def export(self, path, filters=ReportFilter(), *, language="en"):
        path = Path(path)
        extension = path.suffix.lower()
        if language not in ("en", "ar") or extension not in (".csv", ".xlsx"):
            raise ServiceError("invalid_input")
        created = False
        try:
            with self.operation("reports.prepare") as (session, actor):
                cols, stmt, _ = self._query(session, actor, filters)
                rows = session.execute(stmt).mappings().all()
                if not rows:
                    raise ServiceError("empty_records")
            content = render(rows, cols, language, extension)
            # Never hold the database write lock while formatting the workbook.
            # Recheck the entire projection before publishing, including reassignment.
            with self.operation("reports.export", write=True, refresh=False) as (session, actor):
                _, stmt, _ = self._query(session, actor, filters)
                if session.execute(stmt).mappings().all() != rows:
                    raise ServiceError("att_stale")
                record_event(
                    session,
                    actor.id,
                    "attendance.exported",
                    "report",
                    format=extension[1:],
                    row_count=len(rows),
                )
                session.flush()
                with path.open("xb") as stream:
                    created = True
                    stream.write(content)
            return len(rows)
        except FileExistsError:
            raise ServiceError("att_file_exists") from None
        except Exception:
            if created:
                path.unlink(missing_ok=True)
            raise


def render(rows, cols, language, extension):
    def translate(key):
        return REPORT_LABELS[key][language == "ar"]

    def values(row):
        return [translate(row[k]) if k in ("status", "source") else row[k] for k in cols]

    titles = [translate(k) for k in cols]
    if extension == ".csv":
        out = io.StringIO(newline="")
        writer = csv.writer(out, quoting=csv.QUOTE_ALL)
        writer.writerow(titles)
        for row in rows:
            writer.writerow([safe_csv(value) for value in values(row)])
        return out.getvalue().encode("utf-8-sig")
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.utils.exceptions import IllegalCharacterError

    book = Workbook()
    sheet = book.active
    sheet.title = translate("student_summary" if cols == SUMMARY else "attendance_detail")
    sheet.sheet_view.rightToLeft = language == "ar"
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "C2"
    sheet.append(titles)
    sheet.row_dimensions[1].height = 30
    for i, cell in enumerate(sheet[1], 1):
        sheet.column_dimensions[get_column_letter(i)].width = 29 if i == 2 else 20
        cell.fill = PatternFill("solid", fgColor="193561")
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    try:
        for i, row in enumerate(rows, 2):
            sheet.row_dimensions[i].height = 21
            for j, value in enumerate(values(row), 1):
                cell = sheet.cell(i, j, value)
                if isinstance(value, str):
                    cell.data_type = "s"
                if cols[j - 1] == "rate":
                    cell.number_format = '0.00"%"'
                if i % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor="EAF2FF")
                cell.alignment = Alignment(vertical="center")
        sheet.auto_filter.ref = sheet.dimensions
        buffer = io.BytesIO()
        book.save(buffer)
        return buffer.getvalue()
    except (IllegalCharacterError, ValueError, OverflowError):
        raise ServiceError("att_export_error") from None
    finally:
        book.close()


def safe_csv(value):
    """Neutralize formulas and leading controls even when a spreadsheet trims whitespace."""
    if isinstance(value, str) and (
        value.lstrip()
        .lstrip("\ufeff")
        .lstrip()
        .startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
        or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value
