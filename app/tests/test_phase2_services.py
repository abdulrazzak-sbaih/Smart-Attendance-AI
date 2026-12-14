import secrets
from datetime import date, time, timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.core.security import hash_password, utcnow, verify_password
from app.database.models import AuditEvent, Enrollment, User
from app.services.audit_service import AuditService
from app.services.auth_service import SessionHandle
from app.services.consent_service import ConsentService
from app.services.course_service import CourseService
from app.services.department_service import DepartmentService
from app.services.enrollment_service import EnrollmentService
from app.services.lecture_service import LectureService
from app.services.student_service import StudentService
from app.services.user_service import UserService


def test_hashes_are_salted_argon2id_and_not_plaintext():
    password = secrets.token_urlsafe(18)
    first, second = hash_password(password), hash_password(password)
    assert first.startswith("$argon2id$") and first != second
    assert password not in first
    assert verify_password(first, password)
    assert not verify_password(first, "wrong")


@pytest.mark.parametrize("password", ["short", " " * 15, "a" * 129])
def test_weak_passwords_rejected(password):
    with pytest.raises(ServiceError, match="password_length"):
        hash_password(password)


def test_first_run_is_single_use_and_no_plaintext_or_tokens_in_audit(campus, database):
    c = campus
    assert not c["auth"].needs_setup()
    with pytest.raises(ServiceError, match="setup_completed"):
        c["auth"].setup_administrator("another", "Name", c["password"])
    with database.session() as session:
        hashes = session.scalars(select(User.password_hash)).all()
        assert all(h.startswith("$argon2id$") for h in hashes)
        events = " ".join(session.scalars(select(AuditEvent.details)))
        assert c["password"] not in events and c["handle"].token not in events
    assert c["handle"].token not in repr(c["handle"])


def test_failed_logins_lock_and_inactive_accounts_fail_generically(campus, database):
    c = campus
    for _ in range(5):
        with pytest.raises(ServiceError, match="invalid_credentials"):
            c["auth"].login("instructor.test", "wrong")
    with pytest.raises(ServiceError, match="invalid_credentials"):
        c["auth"].login("instructor.test", c["password"])
    with database.session() as session:
        user = session.get(User, c["instructor_id"])
        assert user.failed_attempts == 5 and user.locked_until > utcnow()
        user.locked_until = utcnow() - timedelta(seconds=1)
    assert c["auth"].login("instructor.test", c["password"])
    c["users"].save(
        identifier=c["instructor_id"],
        username="instructor.test",
        full_name="Synthetic Instructor",
        role="instructor",
        active=False,
    )
    for username in ("instructor.test", "unknown"):
        with pytest.raises(ServiceError, match="invalid_credentials"):
            c["auth"].login(username, c["password"])
    with pytest.raises(SessionExpired):
        c["auth"].current(c["instructor"])


def test_password_change_revokes_sessions_and_logout(campus):
    c = campus
    other = c["auth"].login("admin.test", c["password"])
    new = secrets.token_urlsafe(20)
    c["auth"].change_password(c["handle"], c["password"], new)
    for handle in (other, c["handle"]):
        with pytest.raises(SessionExpired):
            c["auth"].current(handle)
    with pytest.raises(ServiceError):
        c["auth"].login("admin.test", c["password"])
    current = c["auth"].login("admin.test", new)
    c["auth"].logout(current)
    assert not c["auth"].is_valid(current)


def test_idle_and_absolute_expiration(campus):
    c = campus
    state = c["auth"]._sessions[c["handle"].token]
    previous = state.last_seen
    assert c["auth"].is_valid(c["handle"])
    assert state.last_seen == previous
    state.last_seen -= timedelta(minutes=31)
    assert not c["auth"].is_valid(c["handle"])
    state = c["auth"]._sessions[c["instructor"].token]
    state.created_at -= timedelta(hours=9)
    assert not c["auth"].is_valid(c["instructor"])


def test_last_administrator_cannot_be_disabled(campus):
    with pytest.raises(ServiceError, match="last_administrator"):
        campus["users"].save(
            identifier=campus["auth"].current(campus["handle"]).id,
            username="admin.test",
            full_name="Admin",
            active=False,
            role="administrator",
        )


@pytest.mark.parametrize("kind", ["users", "departments", "consent", "audit"])
def test_instructor_cannot_call_administrative_services(campus, kind):
    classes = {
        "users": UserService,
        "departments": DepartmentService,
        "consent": ConsentService,
        "audit": AuditService,
    }
    with pytest.raises(AccessDenied):
        classes[kind](campus["auth"], campus["instructor"]).list()
    assert campus["audit"].list()[0]["action"] == "permission.denied"


@pytest.mark.parametrize("handle", [None, SessionHandle("forged-token")])
def test_unauthenticated_services_fail(campus, handle):
    with pytest.raises(SessionExpired):
        StudentService(campus["auth"], handle).list()


def test_student_validation_search_update_and_delete(campus):
    c = campus
    assert c["students"].list("syn-001", c["department_id"], 1)[0]["id"] == c["student_id"]
    assert not c["students"].list("%")
    fields = dict(
        student_number="syn-001",
        full_name="طالب تجريبي",
        department_id=c["department_id"],
        academic_year=2,
    )
    with pytest.raises(ServiceError, match="duplicate"):
        c["students"].save(**fields)
    for invalid in ({"academic_year": 9}, {"full_name": " "}, {"email": "bad"}):
        with pytest.raises(ServiceError):
            c["students"].save(**(fields | invalid), identifier=c["student_id"])
    c["students"].save(**fields, identifier=c["student_id"], status="inactive")
    assert c["students"].details(c["student_id"])["status"] == "inactive"
    assert c["students"].list("طالب")[0]["academic_year"] == 2
    with pytest.raises(ServiceError, match="confirmation_required"):
        c["students"].delete(c["student_id"])
    assert c["students"].delete(c["student_id"], confirmed=True) == "deleted"
    assert not c["students"].list()


def test_student_with_history_is_archived_not_erased(campus):
    c = campus
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    assert c["students"].delete(c["student_id"], confirmed=True) == "archived"
    assert c["students"].details(c["student_id"])["archived"]
    assert not c["enrollments"].list()[0]["active"]
    assert c["students"].list(include_archived=True)


def test_department_dependencies_and_deactivation(campus):
    c = campus
    with pytest.raises(ServiceError, match="has_dependencies"):
        c["departments"].delete(c["department_id"])
    with pytest.raises(ServiceError, match="duplicate"):
        c["departments"].save("synthetic engineering")
    empty = c["departments"].save("Empty Department")
    c["departments"].delete(empty)
    c["departments"].save("Renamed Department", False, c["department_id"])
    with pytest.raises(ServiceError, match="inactive_dependency"):
        c["enrollments"].enroll(c["student_id"], c["course_id"])


def test_course_duplicates_and_instructor_scope(campus):
    c = campus
    fields = dict(code="syn-101", name="Another", department_id=c["department_id"], academic_year=1)
    with pytest.raises(ServiceError, match="duplicate"):
        c["courses"].save(**fields)
    hidden = c["courses"].save(**(fields | {"code": "SYN-202"}))
    scoped = CourseService(c["auth"], c["instructor"])
    assert [r["id"] for r in scoped.list()] == [c["course_id"]]
    with pytest.raises(AccessDenied):
        scoped.save(**fields)
    c["courses"].delete(hidden)
    assert c["courses"].list("computing")[0]["code"] == "SYN-101"


def test_enrollment_history_duplicates_scope_and_status(campus):
    c = campus
    scoped = StudentService(c["auth"], c["instructor"])
    assert not scoped.list()
    with pytest.raises(AccessDenied):
        scoped.details(c["student_id"])
    identifier = c["enrollments"].enroll(c["student_id"], c["course_id"])
    assert scoped.details(c["student_id"])["student_number"] == "SYN-001"
    with pytest.raises(ServiceError, match="duplicate_enrollment"):
        c["enrollments"].enroll(c["student_id"], c["course_id"])
    with pytest.raises(AccessDenied):
        EnrollmentService(c["auth"], c["instructor"]).remove(identifier)
    c["enrollments"].remove(identifier)
    assert c["enrollments"].list(student_id=c["student_id"])[0]["withdrawn_at"]
    assert c["enrollments"].enroll(c["student_id"], c["course_id"]) == identifier
    assert any(r["action"] == "enrollment.reactivated" for r in c["audit"].list())


def lecture_fields(c):
    return dict(
        course_id=c["course_id"],
        instructor_id=c["instructor_id"],
        lecture_date=date(2027, 1, 5),
        start_time=time(9),
        end_time=time(10),
        classroom="B-204",
    )


def test_lecture_times_conflicts_and_instructor_editing(campus):
    c = campus
    scoped = LectureService(c["auth"], c["instructor"])
    fields = lecture_fields(c)
    identifier = scoped.save(**fields)
    with pytest.raises(ServiceError, match="schedule_conflict"):
        c["lectures"].save(**(fields | {"start_time": time(9, 30)}))
    with pytest.raises(ServiceError, match="invalid_times"):
        scoped.save(**(fields | {"end_time": time(8)}))
    scoped.save(**(fields | {"classroom": "B-205"}), identifier=identifier)
    assert scoped.list()[0]["classroom"] == "B-205"
    scoped.cancel(identifier)
    assert scoped.list()[0]["status"] == "cancelled"
    scoped.save(**fields)


def test_unassigned_course_lecture_edit_denied(campus):
    c = campus
    other = c["courses"].save(
        code="SYN-NEW", name="New", department_id=c["department_id"], academic_year=1
    )
    with pytest.raises(AccessDenied):
        LectureService(c["auth"], c["instructor"]).save(
            **(lecture_fields(c) | {"course_id": other})
        )


def test_consent_requires_explicit_choice_and_withdrawal_revokes(campus):
    c = campus
    assert not c["consent"].eligibility(c["student_id"]).valid_consent
    with pytest.raises(ServiceError, match="explicit_consent_required"):
        c["consent"].record(c["student_id"], "granted")
    c["consent"].record(c["student_id"], "refused")
    c["consent"].record(c["student_id"], "granted", explicit=True, notes="Synthetic note")
    eligibility = c["consent"].eligibility(c["student_id"])
    assert eligibility.valid_consent and not eligibility.enrollment_enabled
    assert not c["consent"].eligibility(c["student_id"], policy_version="2.0").valid_consent
    c["consent"].record(c["student_id"], "withdrawn")
    history = c["consent"].list(c["student_id"])
    assert [r["status"] for r in history] == ["withdrawn", "granted", "refused"]
    assert history[0]["consent_at"] == history[1]["consent_at"]
    assert history[0]["withdrawn_at"] and history[0]["recorded_by"] == "admin.test"
    assert not c["consent"].eligibility(c["student_id"]).valid_consent
    assert "Synthetic note" not in str(c["audit"].list())


def test_audit_and_consent_are_immutable_and_enrollment_unique(campus, database):
    c = campus
    c["consent"].record(c["student_id"], "granted", explicit=True)
    for table in ("audit_events", "consent_records"):
        with pytest.raises(IntegrityError), database.session() as session:
            session.execute(text(f"DELETE FROM {table}"))
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    with pytest.raises(IntegrityError), database.session() as session:
        session.add(
            Enrollment(
                student_id=c["student_id"],
                course_id=c["course_id"],
                active=True,
                enrolled_at=utcnow(),
                updated_at=utcnow(),
            )
        )
