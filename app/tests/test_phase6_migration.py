from datetime import time
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from app.biometrics import policy
from app.core.config import PROJECT_ROOT
from app.core.errors import ServiceError
from app.database.connection import Database
from app.database.models import BiometricTemplate
from app.services.admin_recovery import list_administrators
from app.services.attendance_service import AttendanceService
from app.services.biometric_service import BiometricService
from app.services.report_service import ReportService
from app.tests.biometric_support import SyntheticIssuer
from app.tests.conftest import make_campus
from app.tests.test_attendance import lecture
from app.tests.test_biometrics import enroll


def test_upgrade_from_populated_0003_with_encrypted_template(tmp_path, monkeypatch):
    db = Database(Path(tmp_path) / "existing.db")
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    try:
        with db.engine.begin() as con:
            cfg.attributes["connection"] = con
            command.upgrade(cfg, "0003")
        c = make_campus(db)
        issuer = SyntheticIssuer(tmp_path, "admin.test")
        monkeypatch.setattr(policy, "PUBLIC_KEY", issuer.public)
        c["consent"].record(c["student_id"], "granted", explicit=True)
        bio = BiometricService(c["auth"], c["handle"])
        enroll(bio, c["student_id"])
        c["enrollments"].enroll(c["student_id"], c["course_id"])
        lid = lecture(c)

        def snapshot():
            with db.engine.connect() as con:
                return {
                    table: con.exec_driver_sql(f"SELECT * FROM {table} ORDER BY 1").all()
                    for table in inspect(con).get_table_names()
                    if table != "alembic_version"
                }

        before = snapshot()
        db.migrate()
        db.migrate()
        after = snapshot()
        assert all(after[name] == rows for name, rows in before.items())
        with db.engine.begin() as con:
            cfg.attributes["connection"] = con
            command.check(cfg)
            assert con.scalar(text("SELECT version_num FROM alembic_version")) == "0004"
            assert con.exec_driver_sql("PRAGMA integrity_check").scalar_one() == "ok"
            assert not con.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert list_administrators(db.path)[0].username == "admin.test"
        with db.session() as s:
            from app.biometrics.vault import unseal

            assert len(unseal(s.query(BiometricTemplate).one())) == 512
        svc = AttendanceService(c["auth"], c["instructor"])
        svc.open_session(lid)
        svc.check_in(lid, c["student_id"], "present")
        with pytest.raises(RuntimeError, match="attendance history"), db.engine.begin() as con:
            cfg.attributes["connection"] = con
            command.downgrade(cfg, "0003")
        assert svc.roster(lid)["rows"][0]["status"] == "present"
    finally:
        db.close()


def test_export_detects_change_during_render(campus, tmp_path, monkeypatch):
    from app.services import report_service

    c = campus
    lid = lecture(c)
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    svc = AttendanceService(c["auth"], c["instructor"])
    svc.open_session(lid)
    rid = svc.check_in(lid, c["student_id"], "present", attendance_time=time(9))
    render = report_service.render

    def concurrent_edit(*args):
        result = render(*args)
        svc.correct(rid, 1, "late", "Arrival corrected")
        return result

    monkeypatch.setattr(report_service, "render", concurrent_edit)
    path = tmp_path / "out.csv"
    with pytest.raises(ServiceError, match="att_stale"):
        ReportService(c["auth"], c["handle"]).export(path)
    assert not path.exists()
