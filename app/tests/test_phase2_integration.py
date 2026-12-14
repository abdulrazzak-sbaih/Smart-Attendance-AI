"""Permission, atomicity and upgrade regressions across service boundaries."""

import secrets
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.core.config import PROJECT_ROOT
from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.database.connection import Database
from app.database.models import AuditEvent, Department, User
from app.services.auth_service import AuthService
from app.services.consent_service import ConsentService
from app.services.department_service import DepartmentService
from app.services.enrollment_service import EnrollmentService
from app.services.settings_service import Preferences, SettingsService
from app.services.student_service import StudentService
from app.services.user_service import UserService
from app.tests.test_phase2_services import lecture_fields


def test_phase_one_upgrade_preserves_data_and_schema_matches_models(tmp_path):
    database = Database(tmp_path / "phase-one.db")
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    try:
        with database.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0001")
            connection.execute(
                text("INSERT INTO app_settings (id, language, demo_mode) VALUES (1, 'ar', 1)")
            )
        database.migrate()
        database.migrate()
        assert SettingsService(database).load() == Preferences("ar", True)
        with database.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.check(config)
            assert not connection.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert inspect(database.engine).get_indexes("students")
        assert AuthService(database).needs_setup() is not False
    finally:
        database.close()


def test_first_run_is_atomic_across_instances(database):
    first, second = AuthService(database), AuthService(database)
    password = secrets.token_urlsafe(20)

    def setup(auth, name):
        try:
            auth.setup_administrator(name, "Synthetic admin", password)
            return "created"
        except ServiceError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = [
            executor.submit(setup, first, "first.admin"),
            executor.submit(setup, second, "second.admin"),
        ]
        assert sorted(f.result() for f in results) == ["created", "setup_completed"]
    with database.session() as session:
        assert session.scalar(select(func.count(User.id))) == 1
        assert session.scalar(select(func.count(AuditEvent.id))) == 1


def test_password_change_and_deactivation_revoke_other_instance(campus, database):
    c = campus
    other = AuthService(database)
    token = other.login("admin.test", c["password"])
    replacement = secrets.token_urlsafe(20)
    c["auth"].change_password(c["handle"], c["password"], replacement)
    with pytest.raises(SessionExpired):
        other.current(token)
    instructor_token = other.login("instructor.test", c["password"])
    admin = c["auth"].login("admin.test", replacement)
    UserService(c["auth"], admin).save(
        identifier=c["instructor_id"],
        username="instructor.test",
        full_name="Synthetic Instructor",
        active=False,
    )
    with pytest.raises(SessionExpired):
        other.current(instructor_token)


@pytest.mark.parametrize("operation", ["student", "department", "enrollment", "consent", "user"])
def test_direct_instructor_writes_are_denied_and_audited(campus, operation):
    c = campus
    args = (c["auth"], c["instructor"])
    actions = {
        "student": lambda: StudentService(*args).delete(c["student_id"], confirmed=True),
        "department": lambda: DepartmentService(*args).save("Unauthorized"),
        "enrollment": lambda: EnrollmentService(*args).enroll(c["student_id"], c["course_id"]),
        "consent": lambda: ConsentService(*args).record(c["student_id"], "refused"),
        "user": lambda: UserService(*args).save(username="hacker", full_name="Denied"),
    }
    with pytest.raises(AccessDenied):
        actions[operation]()
    assert c["audit"].list()[0]["action"] == "permission.denied"
    assert len(c["students"].list()) == 1


def test_settings_require_admin_after_setup(campus, database):
    c = campus
    for settings in (
        SettingsService(database),
        SettingsService(database, auth=c["auth"], handle=c["instructor"]),
    ):
        with pytest.raises(AccessDenied):
            settings.save(Preferences("ar", True))
    assert SettingsService(database).load() == Preferences()


def test_admin_can_revoke_sessions_without_disabling_account(campus, database):
    c = campus
    other = AuthService(database)
    handle = other.login("instructor.test", c["password"])
    with pytest.raises(AccessDenied):
        UserService(c["auth"], c["instructor"]).revoke_sessions(c["instructor_id"])
    c["users"].revoke_sessions(c["instructor_id"])
    for auth, token in ((other, handle), (c["auth"], c["instructor"])):
        with pytest.raises(SessionExpired):
            auth.current(token)
    assert other.login("instructor.test", c["password"])
    assert any(event["action"] == "sessions.revoked" for event in c["audit"].list())


def test_audit_failure_rolls_back_the_domain_write(campus, database, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("Synthetic audit storage failure")

    monkeypatch.setattr("app.services.department_service.record_event", fail)
    with pytest.raises(OSError):
        campus["departments"].save("Must roll back")
    with database.session() as session:
        assert not session.scalar(select(Department.id).where(Department.name == "Must roll back"))


def test_assigned_instructor_role_and_scheduled_course_are_protected(campus):
    c = campus
    with pytest.raises(ServiceError, match="assigned_instructor"):
        c["users"].save(
            identifier=c["instructor_id"],
            username="instructor.test",
            full_name="Instructor",
            role="administrator",
        )
    c["lectures"].save(**lecture_fields(c))
    with pytest.raises(ServiceError, match="scheduled_assignment"):
        c["courses"].save(
            identifier=c["course_id"],
            code="SYN-101",
            name="Computing",
            department_id=c["department_id"],
            academic_year=1,
        )


def test_completed_lecture_cannot_be_cancelled_through_edit(campus):
    c = campus
    fields = lecture_fields(c)
    identifier = c["lectures"].save(**fields, status="completed")
    with pytest.raises(ServiceError, match="completed_lecture"):
        c["lectures"].save(**fields, identifier=identifier, status="cancelled")


def test_database_rejects_orphans_and_history_mutation(campus, database):
    c = campus
    c["consent"].record(c["student_id"], "refused")
    for table in ("audit_events", "consent_records"):
        with pytest.raises(IntegrityError), database.session() as session:
            session.execute(text(f"UPDATE {table} SET id = id"))
    with pytest.raises(IntegrityError), database.session() as session:
        session.execute(text("UPDATE students SET department_id = 987654"))
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    with pytest.raises(RuntimeError), database.engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0001")
    assert c["students"].details(c["student_id"])


def test_details_catalog_covers_all_service_rows(campus):
    from app.ui.i18n import tr

    c = campus
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    c["consent"].record(c["student_id"], "refused")
    c["lectures"].save(**lecture_fields(c))
    for key in (
        "students",
        "departments",
        "users",
        "courses",
        "lectures",
        "enrollments",
        "consent",
        "audit",
    ):
        for row in c[key].list():
            for field in row:
                assert tr(field, "en") and tr(field, "ar")
