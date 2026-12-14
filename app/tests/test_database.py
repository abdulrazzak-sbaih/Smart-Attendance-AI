import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.database.connection import Database
from app.database.models import AppSettings
from app.services.settings_service import Preferences, SettingsService


def test_migration_is_repeatable_and_preserves_preferences(database):
    service = SettingsService(database)
    service.save(Preferences("ar", True))
    database.migrate()
    assert service.load() == Preferences("ar", True)
    assert set(inspect(database.engine).get_table_names()) == {
        "alembic_version",
        "app_settings",
        "users",
        "departments",
        "students",
        "courses",
        "lectures",
        "enrollments",
        "consent_records",
        "audit_events",
        "biometric_templates",
        "attendance_sessions",
        "attendance_records",
        "attendance_changes",
        "attendance_reviews",
        "security_epoch",
    }
    with database.engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "0004"
        assert connection.scalar(text("PRAGMA foreign_keys")) == 1
        assert connection.scalar(text("PRAGMA journal_mode")) == "wal"
    assert database.is_available()


def test_settings_survive_a_new_database_connection(database):
    service = SettingsService(database, Preferences("ar", False))
    assert service.load() == Preferences("ar", False)
    service.save(Preferences("en", True))
    reopened = Database(database.path)
    try:
        assert SettingsService(reopened).load() == Preferences("en", True)
    finally:
        reopened.close()


def test_failed_transaction_rolls_back(database):
    service = SettingsService(database)
    service.save(Preferences("en", False))
    with pytest.raises(RuntimeError), database.session() as session:
        row = session.get(AppSettings, 1)
        row.language = "ar"
        session.flush()
        raise RuntimeError("Abort the transaction")
    assert service.load() == Preferences("en", False)


@pytest.mark.parametrize(("identifier", "language"), [(2, "en"), (1, "invalid")])
def test_database_constraints_reject_invalid_preferences(database, identifier, language):
    with pytest.raises(IntegrityError), database.session() as session:
        session.add(AppSettings(id=identifier, language=language, demo_mode=False))


@pytest.mark.parametrize(("language", "demo"), [("fr", False), ("en", "true")])
def test_invalid_preferences_rejected_before_persistence(language, demo):
    with pytest.raises(ValueError):
        Preferences(language, demo)
