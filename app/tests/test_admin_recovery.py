"""Recovery uses temporary databases and synthetic credentials, never the local account."""

import json
import secrets
import sqlite3
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import PROJECT_ROOT, AppConfig
from app.core.errors import ServiceError, SessionExpired
from app.core.security import utcnow, verify_password
from app.database.models import Base, User
from app.services import admin_recovery
from app.services.admin_recovery import RecoveryError, list_administrators, reset_administrator
from app.services.auth_service import AuthService
from app.tests.test_phase2_services import lecture_fields
from scripts import recover_admin


def snapshot(database):
    """Compare complete rows in memory; never print production data or credentials."""
    with database.engine.connect() as connection:
        result = {
            table.name: [dict(row) for row in connection.execute(select(table)).mappings()]
            for table in Base.metadata.sorted_tables
        }
        result["revision"] = connection.execute(text("SELECT * FROM alembic_version")).all()
        result["schema"] = connection.execute(
            text("SELECT type, name, sql FROM sqlite_master ORDER BY type, name")
        ).all()
        return result


def prepare_console(monkeypatch, answers, choice="1"):
    answers = iter(answers)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt: choice)
    monkeypatch.setattr(recover_admin.getpass, "getpass", lambda _prompt: next(answers))


def test_reset_preserves_records_and_revokes_only_selected_sessions(campus, database):
    c = campus
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    c["lectures"].save(**lecture_fields(c))
    c["consent"].record(c["student_id"], "granted", explicit=True)
    c["consent"].record(c["student_id"], "withdrawn")
    c["users"].save(
        username="other.admin",
        full_name="Other Synthetic Admin",
        role="administrator",
        password=c["password"],
    )
    other_admin = c["auth"].login("other.admin", c["password"])
    other_instance = AuthService(database)
    remote_session = other_instance.login("admin.test", c["password"])
    selected = list_administrators(database.path)[0]
    before = snapshot(database)
    replacement = secrets.token_urlsafe(24)
    reset_administrator(database.path, selected, replacement)
    after = snapshot(database)
    for name in before.keys() - {"users", "audit_events"}:
        assert before[name] == after[name]
    for old, new in zip(before["users"], after["users"], strict=True):
        if old["id"] != selected.id:
            assert old == new
            continue
        changed = {key for key in old if old[key] != new[key]}
        assert changed == {"password_hash", "password_version", "updated_at"}
        assert new["password_version"] == old["password_version"] + 1
        assert new["password_hash"].startswith("$argon2id$")
        assert verify_password(new["password_hash"], replacement)
    assert after["audit_events"][:-1] == before["audit_events"]
    event = after["audit_events"][-1]
    assert (event["action"], event["user_id"], event["entity_id"]) == (
        "password.recovered",
        None,
        selected.id,
    )
    assert json.loads(event["details"]) == {"reason": "local_recovery"}
    assert replacement not in str(after["audit_events"])
    assert "$argon2" not in str(after["audit_events"])
    for auth, handle in ((c["auth"], c["handle"]), (other_instance, remote_session)):
        with pytest.raises(SessionExpired):
            auth.current(handle)
    assert c["auth"].current(c["instructor"]).role == "instructor"
    assert c["auth"].current(other_admin).username == "other.admin"
    with pytest.raises(ServiceError, match="invalid_credentials"):
        c["auth"].login(selected.username, c["password"])
    assert c["auth"].current(c["auth"].login(selected.username, replacement)).id == selected.id


@pytest.mark.parametrize("state", ["inactive", "locked"])
def test_reset_preserves_activation_and_lockout_rules(campus, database, state):
    selected = list_administrators(database.path)[0]
    locked_until = utcnow() + timedelta(minutes=5)
    with database.session() as session:
        user = session.get(User, selected.id)
        user.active = state != "inactive"
        user.failed_attempts = 5
        user.locked_until = locked_until
    password = secrets.token_urlsafe(24)
    reset_administrator(database.path, selected, password)
    with database.session() as session:
        user = session.get(User, selected.id)
        assert user.active == (state != "inactive")
        assert user.failed_attempts == 5
        assert user.locked_until == locked_until
    with pytest.raises(ServiceError, match="invalid_credentials"):
        campus["auth"].login(selected.username, password)
    if state == "locked":
        # Simulate normal expiry in the test, never clear a real account's lockout.
        with database.session() as session:
            session.get(User, selected.id).locked_until = utcnow() - timedelta(seconds=1)
        assert campus["auth"].login(selected.username, password)


@pytest.mark.parametrize("change", ["version", "username", "role", "missing", "instructor"])
def test_changed_or_non_administrator_selection_is_rejected(campus, database, change):
    selected = list_administrators(database.path)[0]
    with database.session() as session:
        user = session.get(User, selected.id)
        if change == "version":
            user.password_version += 1
        elif change == "username":
            user.username = "renamed.admin"
        elif change == "role":
            user.role = "instructor"
        elif change == "missing":
            selected = replace(selected, id=999999)
        else:
            selected = replace(selected, id=campus["instructor_id"], username="instructor.test")
    before = snapshot(database)
    with pytest.raises(RecoveryError, match="account changed"):
        reset_administrator(database.path, selected, secrets.token_urlsafe(24))
    assert snapshot(database) == before


def test_stale_selection_cannot_overwrite_another_reset(campus, database):
    selected = list_administrators(database.path)[0]
    password = secrets.token_urlsafe(24)
    reset_administrator(database.path, selected, password)
    with pytest.raises(RecoveryError):
        reset_administrator(database.path, selected, secrets.token_urlsafe(24))
    assert campus["auth"].login(selected.username, password)


def test_concurrent_resets_allow_only_one_selected_version(campus, database):
    selected = list_administrators(database.path)[0]
    passwords = [secrets.token_urlsafe(24) for _ in range(2)]

    def reset(index):
        try:
            reset_administrator(database.path, selected, passwords[index])
            return index
        except RecoveryError:
            return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        winners = [index for index in executor.map(reset, range(2)) if index is not None]
    assert len(winners) == 1
    assert campus["auth"].login(selected.username, passwords[winners[0]])


def test_password_and_session_version_roll_back_if_audit_insert_fails(campus, database):
    selected = list_administrators(database.path)[0]
    with database.engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TRIGGER reject_recovery BEFORE INSERT ON audit_events "
            "WHEN NEW.action = 'password.recovered' BEGIN SELECT RAISE(ABORT, 'blocked'); END"
        )
    before = snapshot(database)
    with pytest.raises(SQLAlchemyError):
        reset_administrator(database.path, selected, secrets.token_urlsafe(24))
    assert snapshot(database) == before
    assert campus["auth"].current(campus["handle"]).username == selected.username


def test_list_is_read_only_and_excludes_hashes_and_instructors(
    campus, database, monkeypatch, capsys
):
    before = snapshot(database)
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("List must not prompt"))
    assert recover_admin.main(["--data-dir", str(database.path.parent), "--list"]) == 0
    output = capsys.readouterr()
    assert "admin.test (active)" in output.out
    assert "instructor.test" not in output.out
    assert "$argon2" not in output.out + output.err
    assert campus["password"] not in output.out + output.err
    assert snapshot(database) == before
    with admin_recovery._existing_session(database.path) as session:
        with pytest.raises(SQLAlchemyError):
            session.execute(text("UPDATE users SET password_version = password_version + 1"))
    assert snapshot(database) == before


def test_interactive_command_resets_selected_account_and_new_login_works(
    campus, database, monkeypatch, capsys
):
    campus["users"].save(
        username="second.admin",
        full_name="Second Synthetic Admin",
        role="administrator",
        password=campus["password"],
    )
    password = secrets.token_urlsafe(24)
    prepare_console(monkeypatch, [password, password], choice="2")
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == 0
    output = capsys.readouterr()
    assert "Password reset for second.admin" in output.out
    assert password not in output.out + output.err
    assert "$argon2" not in output.out + output.err
    assert campus["auth"].login("second.admin", password)
    assert campus["auth"].current(campus["handle"]).username == "admin.test"


@pytest.mark.parametrize(
    "passwords", [["a" * 12, "b" * 12], ["short"] * 2, [" " * 12] * 2, ["a" * 129] * 2]
)
def test_mismatch_and_invalid_password_leave_database_unchanged(
    campus, database, monkeypatch, capsys, passwords
):
    before = snapshot(database)
    prepare_console(monkeypatch, passwords)
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == 1
    assert "No changes made" in capsys.readouterr().err
    assert snapshot(database) == before


@pytest.mark.parametrize("choice", ["0", "3", "-1", "admin.test", "1.0", "²", "q"])
def test_invalid_or_cancelled_selection_never_prompts_password(
    campus, database, monkeypatch, choice
):
    before = snapshot(database)
    prepare_console(monkeypatch, [], choice=choice)
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == (
        0 if choice == "q" else 1
    )
    assert snapshot(database) == before


@pytest.mark.parametrize("failure", ["redirected", "echo", "eof", "interrupt"])
def test_unsafe_input_or_interruption_leaves_data_unchanged(
    campus, database, monkeypatch, capsys, failure
):
    before = snapshot(database)
    prepare_console(monkeypatch, [])
    if failure == "redirected":
        monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    else:

        def fail(_prompt):
            if failure == "echo":
                warnings.warn(
                    "Password input may be echoed",
                    recover_admin.getpass.GetPassWarning,
                    stacklevel=2,
                )
                pytest.fail("Must abort before a visible input fallback")
            raise EOFError() if failure == "eof" else KeyboardInterrupt()

        monkeypatch.setattr(recover_admin.getpass, "getpass", fail)
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == 1
    assert "Traceback" not in capsys.readouterr().err
    assert snapshot(database) == before


def test_unexpected_errors_do_not_print_secrets(campus, database, monkeypatch, capsys):
    password = secrets.token_urlsafe(24)
    prepare_console(monkeypatch, [password, password])

    def fail(*_args):
        raise RuntimeError(f"sensitive bound parameter: {password}")

    monkeypatch.setattr(recover_admin, "reset_administrator", fail)
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == 1
    output = capsys.readouterr()
    assert password not in output.out + output.err
    assert "Traceback" not in output.err


@pytest.mark.parametrize("kind", ["missing", "empty", "invalid", "old"])
def test_missing_or_incompatible_database_is_not_created_or_migrated(tmp_path, kind, capsys):
    directory = tmp_path / "existing"
    path = directory / "attendance.db"
    if kind != "missing":
        directory.mkdir()
        if kind == "invalid":
            path.write_bytes(b"not a database")
        else:
            with sqlite3.connect(path) as connection:
                if kind == "old":
                    connection.execute("CREATE TABLE alembic_version(version_num TEXT)")
                    connection.execute("INSERT INTO alembic_version VALUES ('0001')")
        original = path.read_bytes()
    assert recover_admin.main(["--data-dir", str(directory), "--list"]) == 1
    assert "Traceback" not in capsys.readouterr().err
    if kind == "missing":
        assert not directory.exists()
    else:
        assert path.read_bytes() == original


def test_no_administrators_creates_no_default_account(database):
    before = snapshot(database)
    assert recover_admin.main(["--data-dir", str(database.path.parent)]) == 1
    assert snapshot(database) == before


@pytest.mark.parametrize("write", [False, True])
def test_file_disappearing_after_existence_check_is_not_recreated(tmp_path, monkeypatch, write):
    path = tmp_path / "missing.db"
    monkeypatch.setattr(Path, "is_file", lambda _: True)
    with pytest.raises(SQLAlchemyError), admin_recovery._existing_session(path, write=write):
        pytest.fail("SQLite mode must refuse to open a missing file")
    assert not path.exists()


def test_default_config_matches_application(campus, database, monkeypatch, capsys):
    monkeypatch.setattr(recover_admin, "load_config", lambda: AppConfig(database.path.parent))
    assert recover_admin.main(["--list"]) == 0
    assert str(database.path) in capsys.readouterr().out


def test_module_entrypoint_lists_and_rejects_redirected_password_input(campus, database):
    command = [
        sys.executable,
        "-m",
        "scripts.recover_admin",
        "--data-dir",
        str(database.path.parent),
    ]
    before = snapshot(database)
    listed = subprocess.run(
        command + ["--list"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert listed.returncode == 0
    assert "admin.test" in listed.stdout and "$argon2" not in listed.stdout
    rejected = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        input="1\n",
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert rejected.returncode == 1
    assert "interactive PowerShell" in rejected.stderr
    assert snapshot(database) == before
