"""Attendance integrity, privacy, reports and two-instance regressions."""

import csv
import secrets
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, time, timedelta
from threading import Barrier
from time import monotonic
from uuid import uuid4

import pytest
from openpyxl import load_workbook
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.config import PROJECT_ROOT
from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.database.models import AttendanceChange, AttendanceRecord
from app.services.attendance_service import AttendanceService, ReviewNotice
from app.services.report_service import ReportFilter, ReportService
from app.tests.test_biometric_ui import dialog_click, setup_authorized
from app.tests.test_biometric_ui import live as live


def lecture(c, day=0):
    return c["lectures"].save(
        course_id=c["course_id"],
        instructor_id=c["instructor_id"],
        lecture_date=date(2026, 11, 5) + timedelta(days=day),
        start_time=time(9),
        end_time=time(10),
        classroom="Test room",
    )


@pytest.fixture
def registry(campus):
    c = campus
    c["enrollment_id"] = c["enrollments"].enroll(c["student_id"], c["course_id"])
    c["lect"] = lecture(c)
    service = AttendanceService(c["auth"], c["instructor"])
    service.open_session(c["lect"], grace_minutes=7)
    c["attendance"] = service
    c["reports"] = ReportService(c["auth"], c["instructor"])
    return c


def test_session_rules_and_no_inferred_absences(registry):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    assert a.lectures()[0]["session"] == "open"
    assert a.roster(lid)["rows"][0]["status"] == "unmarked"
    with pytest.raises(ServiceError, match="att_already_opened"):
        a.open_session(lid)
    with pytest.raises(ServiceError, match="att_locked_lecture"):
        c["lectures"].cancel(lid)
    a.close_session(lid)
    assert a.roster(lid)["closed"]
    assert not c["reports"].page()["rows"]
    for action in [
        lambda: a.close_session(lid),
        lambda: a.check_in(lid, sid),
        lambda: a.request_review(lid, sid),
        lambda: a.open_session(lid),
    ]:
        with pytest.raises(ServiceError):
            action()


@pytest.mark.parametrize("grace", [-1, 181, True, 0.5])
def test_invalid_rules(registry, grace):
    with pytest.raises(ServiceError, match="invalid_input"):
        registry["attendance"].open_session(lecture(registry, 1), grace_minutes=grace)


@pytest.mark.parametrize(("arrival", "state"), [(time(9, 7), "present"), (time(9, 7, 1), "late")])
def test_auto_rule_boundary(registry, arrival, state):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    record = a.check_in(lid, sid, attendance_time=arrival)
    assert a.history(record)[0]["status"] == state
    with pytest.raises(ServiceError, match="att_duplicate"):
        a.check_in(lid, sid, "present")


def test_no_edits_to_cancelled_or_completed_lectures(registry):
    lid = lecture(registry, 2)
    registry["lectures"].cancel(lid)
    with pytest.raises(ServiceError, match="att_invalid_lecture"):
        registry["attendance"].open_session(lid)


def test_history_void_restore_after_close(registry, database):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    r = a.check_in(lid, sid, "absent")
    a.close_session(lid)
    with pytest.raises(ServiceError, match="att_reason_required"):
        a.correct(r, 1, "late", " ")
    a.correct(r, 1, "late", "Clerical error", attendance_time=time(9, 14))
    with pytest.raises(ServiceError, match="att_stale"):
        a.correct(r, 1, "present", "Stale")
    a.void(r, 2, "Incorrect record")
    assert c["reports"].page()["total"] == 0
    a.correct(r, 3, "present", "Verified in person", attendance_time=time(9))
    assert [h["status"] for h in a.history(r)] == ["present", "voided", "late", "absent"]
    assert a.history(r)[2]["attendance_time"] == time(9, 14)
    events = c["audit"].list()
    assert {
        "attendance.created",
        "attendance.updated",
        "attendance.deleted",
        "attendance.opened",
        "attendance.closed",
    } <= {e["action"] for e in events}
    for sql in (
        "DELETE FROM attendance_records",
        "DELETE FROM attendance_changes",
        "DELETE FROM attendance_sessions",
        "UPDATE attendance_changes SET reason='overwrite'",
    ):
        with pytest.raises(IntegrityError), database.write_session() as s:
            s.execute(text(sql))


def test_duplicate_db_guard(registry, database):
    c = registry
    c["attendance"].check_in(c["lect"], c["student_id"], "late")
    with pytest.raises(IntegrityError), database.write_session() as s:
        s.execute(
            text("""INSERT INTO attendance_records
            SELECT NULL,lecture_id,student_id,status,source,attendance_time,created_at,updated_at,
            responsible_id,version FROM attendance_records""")
        )


def test_audit_failure_rolls_back_every_part(registry, database):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    case = a.request_review(lid, sid)
    with database.engine.begin() as con:
        con.exec_driver_sql("""CREATE TRIGGER reject_audit BEFORE INSERT ON audit_events
            WHEN NEW.action='review.confirmed' BEGIN SELECT RAISE(ABORT,'test'); END""")
    with pytest.raises(ServiceError):
        a.decide(case, "confirmed")
    assert a.reviews(lid)[0]["decision"] == "pending"
    with database.session() as s:
        assert not s.scalar(select(AttendanceRecord))
        assert not s.scalar(select(AttendanceChange))


@pytest.mark.parametrize("operation", ["open", "check_in", "review", "correct"])
def test_two_writers_only_one_commits(registry, operation):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    if operation == "open":
        lid = lecture(c, 2)

        def action(svc):
            return svc.open_session(lid)
    elif operation == "review":
        rid = a.request_review(lid, sid)

        def action(svc):
            return svc.decide(rid, "confirmed")
    elif operation == "correct":
        rid = a.check_in(lid, sid, "present")

        def action(svc):
            return svc.correct(rid, 1, "late", "Verified arrival")
    else:

        def action(svc):
            return svc.check_in(lid, sid, "present")

    barrier = Barrier(2)

    def run(handle):
        svc = AttendanceService(c["auth"], handle)
        barrier.wait(5)
        try:
            action(svc)
            return "ok"
        except ServiceError as error:
            return error.code

    with ThreadPoolExecutor(2) as executor:
        result = list(executor.map(run, [c["handle"], c["instructor"]]))
    assert result.count("ok") == 1
    assert set(result) - {"ok"} <= {"att_duplicate", "att_stale", "att_already_opened"}


def test_enrollment_rechecked_at_review_and_submission(registry):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    case = a.request_review(lid, sid)
    with pytest.raises(ServiceError, match="att_duplicate"):
        a.check_in(lid, sid)
    c["enrollments"].remove(c["enrollment_id"])
    with pytest.raises(ServiceError, match="att_not_enrolled"):
        a.decide(case, "confirmed")
    a.decide(case, "rejected", reason="No longer enrolled")
    with pytest.raises(ServiceError, match="att_not_enrolled"):
        a.check_in(lid, sid)
    assert not c["reports"].page()["rows"]


@pytest.mark.parametrize("kind", ["unknown", "uncertain", "recognized"])
def test_future_events_only_create_unassigned_review(registry, kind, monkeypatch):
    c = registry
    a = AttendanceService(c["auth"], c["handle"])
    lid = c["lect"]
    event = ReviewNotice(uuid4(), kind)
    with pytest.raises(AccessDenied, match="att_no_feed"):
        a.submit_notice(lid, event)
    monkeypatch.setattr("app.services.attendance_service.authorize_notice", lambda *_: None)
    with pytest.raises(AccessDenied):
        c["attendance"].submit_notice(lid, event)
    case = a.submit_notice(lid, event)
    with pytest.raises(ServiceError):
        a.submit_notice(lid, event)
    assert a.roster(lid)["rows"][0]["status"] == "unmarked"
    assert a.reviews(lid)[0]["student_id"] is None
    assert c["reports"].page()["rows"][0]["status"] == "pending"
    assert not c["reports"].page(ReportFilter(summary=True))["rows"]
    with pytest.raises(ServiceError, match="att_assign"):
        a.decide(case, "confirmed")
    a.close_session(lid)
    c["attendance"].decide(
        case,
        "corrected",
        student_id=c["student_id"],
        status="excused",
        reason="Verified by instructor",
    )
    with pytest.raises(ServiceError, match="att_stale"):
        a.decide(case, "rejected", reason="Stale")
    assert c["reports"].page()["rows"][0]["status"] == "excused"


def test_unassigned_instructor_and_revocation(registry, tmp_path):
    c = registry
    a, lid, sid = c["attendance"], c["lect"], c["student_id"]
    case = a.request_review(lid, sid)
    r = a.decide(case, "confirmed")
    pw = secrets.token_urlsafe(20)
    c["users"].save(username="other.person", full_name="Fixture", password=pw)
    other = c["auth"].login("other.person", pw)
    svc = AttendanceService(c["auth"], other)
    reports = ReportService(c["auth"], other)
    assert not svc.lectures() and not reports.page()["rows"]
    path = tmp_path / "private.xlsx"
    for action in (
        lambda: svc.roster(lid),
        lambda: svc.reviews(lid),
        lambda: svc.history(r),
        lambda: svc.correct(r, 1, "late", "Incorrect"),
        lambda: svc.decide(case, "confirmed"),
        lambda: svc.void(r, 1, "Wrong"),
        lambda: svc.open_session(lid),
        lambda: svc.close_session(lid),
        lambda: reports.export(path, ReportFilter(lecture_id=lid)),
        lambda: reports.page(ReportFilter(course_id=c["course_id"])),
    ):
        with pytest.raises(AccessDenied):
            action()
    assert not path.exists()
    c["users"].revoke_sessions(c["instructor_id"])
    with pytest.raises(SessionExpired):
        c["reports"].export(path)
    with pytest.raises(SessionExpired):
        a.roster(lid)
    assert not path.exists()


def test_report_math_and_filters(registry):
    c = registry
    a, sid, reports = c["attendance"], c["student_id"], c["reports"]
    for day, status in enumerate(["present", "late", "excused", "absent", "pending", "excused"]):
        lid = lecture(c, day) if day else c["lect"]
        if day:
            a.open_session(lid, count_excused=day == 5)
        if status == "pending":
            a.request_review(lid, sid)
        else:
            a.check_in(lid, sid, status)
        a.close_session(lid)
    result = reports.page(ReportFilter(student_id=sid, summary=True))["rows"][0]
    assert result["rate"] == 50 and result["counted"] == 4 and result["excused"] == 2
    assert result["late"] == result["absent"] == result["pending"] == 1
    filters = ReportFilter(
        start=date(2026, 11, 6),
        end=date(2026, 11, 8),
        search="syn-00",
        course_id=c["course_id"],
        sort="date",
        descending=True,
    )
    assert reports.page(filters, size=1)["total"] == 3
    assert reports.page(filters, size=1, page=2)["rows"][0]["date"] == date(2026, 11, 7)
    assert reports.page(ReportFilter(lecture_id=lid))["total"] == 1
    assert reports.page(ReportFilter(status="excused"))["total"] == 2
    assert not reports.page(ReportFilter(search="%"))["rows"]
    for invalid in [
        replace(filters, end=date(2000, 1, 1)),
        replace(filters, sort="bad sql"),
        replace(filters, summary=True, status="late"),
    ]:
        with pytest.raises(ServiceError):
            reports.page(invalid)


def test_bilingual_exports_no_formulas_or_secrets(registry, tmp_path):
    c = registry
    c["students"].save(
        identifier=c["student_id"],
        student_number="SYN-001",
        full_name="=2+2",
        department_id=c["department_id"],
        academic_year=1,
    )
    a = c["attendance"]
    for i in range(3):
        lid = lecture(c, i) if i else c["lect"]
        if i:
            a.open_session(lid)
        a.check_in(lid, c["student_id"], "present")
    svc = c["reports"]
    csvfile, excel = tmp_path / "marks.csv", tmp_path / "marks.xlsx"
    assert svc.export(csvfile) == 3
    with csvfile.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))
        assert len(rows) == 4 and rows[1][1] == "'=2+2"
        assert "reason" not in rows[0]
    assert svc.export(excel, ReportFilter(summary=True), language="ar") == 1
    book = load_workbook(excel)
    assert book.active.sheet_view.rightToLeft
    assert book.active["B2"].value == "=2+2" and book.active["B2"].data_type == "s"
    assert book.active["I2"].value == 100
    book.close()
    with pytest.raises(ServiceError, match="att_file_exists"):
        svc.export(excel)
    assert c["audit"].list()[0]["action"] == "attendance.exported"


@pytest.mark.parametrize("operation", ["withdraw", "revoke"])
def test_independent_process_clears_label_without_next_frame(
    live, campus, tmp_path, qtbot, monkeypatch, operation, database
):
    window, page, bio, d = live
    setup_authorized(bio, campus, monkeypatch, tmp_path, qtbot)
    bio.manage.click()
    dialog_click(bio.toggle)
    qtbot.waitUntil(lambda: "SYN-001" in bio.results.text(), timeout=5000)
    old = d.result
    page.frame_timer.stop()
    d.timer.stop()
    child = """
import sys
from pathlib import Path
from app.database.connection import Database
from app.services.auth_service import AuthService
from app.services.consent_service import ConsentService
from app.services.user_service import UserService
db=Database(Path(sys.argv[1]))
auth=AuthService(db)
handle=auth.login("admin.test",sys.stdin.read())
if sys.argv[2]=="withdraw":
    ConsentService(auth,handle).record(int(sys.argv[3]),"withdrawn")
else:
    UserService(auth,handle).revoke_sessions(auth.actor_id(handle))
db.close()
"""
    result = subprocess.run(
        [sys.executable, "-c", child, str(database.path), operation, str(campus["student_id"])],
        input=campus["password"],
        capture_output=True,
        text=True,
        timeout=20,
        cwd=PROJECT_ROOT,
    )
    assert result.returncode == 0
    assert d.job and bio.results.text()
    d.outputs.put(replace(old, captured_at=monotonic()))
    d.poll()
    assert not d.job and not bio.results.text() and not page.preview.detection_result.matches
    if operation == "withdraw":
        assert d.biometrics.review(campus["student_id"]) is None
    else:
        assert not campus["auth"].is_valid(campus["handle"])
