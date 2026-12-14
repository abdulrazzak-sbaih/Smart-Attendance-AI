"""All faces are geometric drawings. No production databases, real identities or images."""

import secrets
import subprocess
import sys
from dataclasses import replace
from datetime import timedelta
from time import monotonic
from types import SimpleNamespace

import numpy as np
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.biometrics import policy, vault
from app.biometrics.embedding import SFace, normalized
from app.biometrics.matching import Matcher
from app.biometrics.policy import OperatingPoint
from app.core.config import PROJECT_ROOT
from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.core.security import utcnow
from app.database.connection import Database
from app.database.models import AuditEvent, BiometricTemplate
from app.services.auth_service import AuthService
from app.services.biometric_service import BiometricService
from app.tests.biometric_support import SyntheticIssuer
from app.tests.synthetic_faces import cartoon_face, cartoon_pair
from app.vision.biometric_job import BiometricJob
from app.vision.detector import YuNetDetector
from app.vision.types import DetectionConfig


@pytest.fixture
def service(campus):
    return BiometricService(campus["auth"], campus["handle"])


@pytest.fixture
def issuer(tmp_path, monkeypatch):
    signing = SyntheticIssuer(tmp_path, "admin.test")
    monkeypatch.setattr(policy, "PUBLIC_KEY", signing.public)
    return signing


@pytest.fixture
def grant(campus):
    return campus["consent"].record(campus["student_id"], "granted", explicit=True)


def enroll(service, student_id, frame=None):
    req = service.prepare(student_id, confirmed=True)
    service.enroll(
        req, cartoon_face() if frame is None else frame, monotonic(), cancelled=lambda: False
    )


def match(service, run, frame=None):
    frame = cartoon_face() if frame is None else frame
    boxes, rows = YuNetDetector(DetectionConfig()).detect_aligned(frame)
    return service.recognize(run, frame, list(enumerate(boxes, 1)), rows, monotonic())


def test_0002_populated_upgrade_preserves_rows_and_recovery(tmp_path):
    db = Database(tmp_path / "attendance.db")
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    with db.engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0002")
    auth = AuthService(db)
    password = secrets.token_urlsafe(24)
    auth.setup_administrator("migration.admin", "Synthetic", password)
    from app.services.admin_recovery import list_administrators

    assert list_administrators(db.path)[0].username == "migration.admin"
    with db.engine.connect() as con:
        names = inspect(con).get_table_names()
        rows = {
            name: con.exec_driver_sql(f"SELECT * FROM {name}").all()
            for name in names
            if name != "alembic_version"
        }
    db.migrate()
    db.migrate()
    with db.engine.connect() as con:
        for name, before in rows.items():
            assert con.exec_driver_sql(f"SELECT * FROM {name}").all() == before
        assert not con.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert con.scalar(text("SELECT COUNT(*) FROM biometric_templates")) == 0
    assert list_administrators(db.path)[0].username == "migration.admin"
    assert auth.login("migration.admin", password)
    db.close()


def test_real_sface_alignment_and_model_hash(tmp_path):
    frame = cartoon_face()
    detector = YuNetDetector(DetectionConfig(input_size=320))
    boxes, rows = detector.detect_aligned(frame)
    assert len(boxes) == 1
    model = SFace()
    sample = model.embed(frame, rows[boxes[0]])
    assert sample.shape == (128,) and np.isclose(np.linalg.norm(sample), 1)
    assert np.dot(sample, model.embed(frame, rows[boxes[0]])) > 0.999
    with pytest.raises(ServiceError, match="bio_quality"):
        model.embed(frame, np.zeros(15, dtype=np.float32))
    bad = tmp_path / "bad.onnx"
    bad.write_bytes(b"bad")
    for path in (bad, tmp_path / "missing"):
        with pytest.raises(ServiceError, match="bio_model_error"):
            SFace(path)


@pytest.mark.parametrize(
    "vector", [np.zeros(128), np.ones(127), np.full(128, np.nan), np.full(128, np.inf)]
)
def test_invalid_embedding_rejected(vector):
    with pytest.raises(ServiceError, match="bio_vector_error"):
        normalized(vector)


def test_real_dpapi_aes_gcm_randomized_and_context_bound():
    value = secrets.token_bytes(512)

    def protect():
        row = SimpleNamespace(
            student_id=5,
            consent_id=2,
            enrolled_by=3,
            model_version=policy.MODEL_VERSION,
            approval_ref="MOCK",
            enrolled_at=utcnow(),
        )
        vault.seal(row, value)
        assert vault.unseal(row) == value
        return row

    first, second = protect(), protect()
    assert first.ciphertext != second.ciphertext and first.protected_key != second.protected_key
    for field in ("ciphertext", "nonce", "protected_key"):
        row = protect()
        blob = getattr(row, field)
        setattr(row, field, bytes([blob[0] ^ 1]) + blob[1:])
        with pytest.raises(ServiceError, match="bio_key_error"):
            vault.unseal(row)
    for field in ("student_id", "consent_id", "model_version", "enrolled_by", "approval_ref"):
        row = protect()
        setattr(row, field, "modified")
        with pytest.raises(ServiceError, match="bio_key_error"):
            vault.unseal(row)


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "tamper",
        "host",
        "directory",
        "expired",
        "operator",
        "model",
        "purpose",
        "enrollment",
    ],
)
def test_unsigned_or_wrong_scope_cannot_enroll(service, campus, issuer, grant, change):
    if change == "missing":
        issuer.public.unlink()
    elif change == "tamper":
        issuer.path.write_bytes(issuer.path.read_bytes() + b" ")
    else:
        key = {"expired": "expires", "operator": "administrators", "model": "model_sha256"}.get(
            change, change
        )
        issuer.doc[key] = {
            "expired": "2020-01-01T00:00:00+00:00",
            "operator": ["other"],
            "enrollment": False,
        }.get(change, "wrong")
        issuer.sign()
    with pytest.raises(ServiceError, match="bio_no_approval"):
        service.prepare(campus["student_id"], confirmed=True)


@pytest.mark.parametrize(
    "invalid", ["missing", "unconsented", "unvalidated", "empty", "margin", "frames", "nonfinite"]
)
def test_cannot_recognize_without_validated_signed_profile(service, issuer, invalid):
    v = issuer.doc["validation"]
    if invalid == "missing":
        issuer.doc.pop("validation")
    elif invalid == "empty":
        v["impostor_trials"] = 0
    elif invalid in {"unconsented", "unvalidated"}:
        v["consented" if invalid == "unconsented" else "held_out"] = False
    else:
        key = "threshold" if invalid == "nonfinite" else invalid
        v["operating_point"][key] = {"margin": 0, "frames": 1, "threshold": float("nan")}[key]
    issuer.sign()
    with pytest.raises(ServiceError, match="bio_no_validation"):
        service.begin_recognition(confirmed=True)


def test_instructor_cannot_invoke_biometric_actions(campus, issuer, grant):
    b = BiometricService(campus["auth"], campus["instructor"])
    sid = campus["student_id"]
    for op in (
        lambda: b.prepare(sid, confirmed=True),
        lambda: b.review(sid),
        lambda: b.remove(sid, confirmed=True),
        lambda: b.begin_recognition(confirmed=True),
    ):
        with pytest.raises(AccessDenied):
            op()
    assert campus["audit"].list()[0]["action"] == "permission.denied"


def test_consent_required_and_preview_cannot_enroll_automatically(campus, issuer, service):
    sid = campus["student_id"]
    with pytest.raises(ServiceError, match="confirmation_required"):
        service.prepare(sid)
    with pytest.raises(ServiceError, match="confirmation_required"):
        service.begin_recognition()
    for decision in (None, "refused", "wrong_policy", "wrong_purpose"):
        if decision:
            campus["consent"].record(
                sid,
                "refused" if decision == "refused" else "granted",
                explicit=True,
                policy_version="wrong" if decision == "wrong_policy" else "1.0",
                purpose="other" if decision == "wrong_purpose" else policy.PURPOSE,
            )
        with pytest.raises(ServiceError, match="bio_no_consent"):
            service.prepare(sid, confirmed=True)
    assert service.review(sid) is None


@pytest.mark.parametrize("bad", ["two", "none", "quality", "stale", "cancel", "changed_grant"])
def test_rejected_captures_create_no_template(campus, issuer, service, grant, bad, monkeypatch):
    sid = campus["student_id"]
    request = service.prepare(sid, confirmed=True)
    frame = cartoon_pair() if bad == "two" else cartoon_face()
    if bad == "none":
        frame.fill(0)
    if bad == "stale":
        request = replace(request, requested_at=monotonic() - 10)
    if bad == "changed_grant":
        campus["consent"].record(sid, "granted", explicit=True)
    if bad == "quality":
        monkeypatch.setattr(
            "app.vision.quality.assess_quality",
            lambda *_: SimpleNamespace(issues=("quality_blur",)),
        )
    with pytest.raises(ServiceError, match="bio_(quality|one_face|expired)"):
        service.enroll(request, frame, monotonic(), cancelled=lambda: bad == "cancel")
    assert service.review(sid) is None


def test_end_to_end_encrypted_storage_withdrawal_and_session_rules(
    campus, issuer, service, grant, database, monkeypatch
):
    sid = campus["student_id"]
    eligibility = campus["consent"].eligibility(sid)
    assert eligibility.enrollment_enabled
    enroll(service, sid)
    assert service.review(sid)["consent_id"] == grant
    with pytest.raises(ServiceError, match="bio_exists"):
        enroll(service, sid)
    run = BiometricJob(1, service, service.begin_recognition(confirmed=True), None)
    state = campus["auth"]._sessions[campus["handle"].token]
    before = state.last_seen
    for _ in range(2):
        candidate = match(service, run)[1]
        assert candidate.state == "bio_uncertain" and not candidate.identity
    result = match(service, run)[1]
    assert result.state == "bio_recognized" and "SYN-001" in result.identity
    assert state.last_seen == before
    with database.session() as session:
        row = session.scalar(select(BiometricTemplate))
        raw = vault.unseal(row)
        assert len(raw) == 512 and len(row.ciphertext) == 528
        assert raw not in row.ciphertext and raw not in row.protected_key
        assert raw not in database.path.read_bytes()
        wal = database.path.with_name(database.path.name + "-wal")
        if wal.exists():
            assert raw not in wal.read_bytes()
        assert all("SYN-001" not in item.details for item in session.scalars(select(AuditEvent)))
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.execute(text("UPDATE biometric_templates SET student_id=student_id"))
    campus["consent"].record(sid, "withdrawn")
    assert service.review(sid) is None
    with pytest.raises(ServiceError, match="bio_empty"):
        match(service, run)
    assert len(campus["consent"].list(sid)) == 2
    actions = [event["action"] for event in campus["audit"].list()]
    assert "biometric.enrolled" in actions and "biometric.deleted" in actions
    assert "consent.withdrawn" in actions


@pytest.mark.parametrize(
    "action", ["refused", "renewed", "archive", "inactive", "manual", "department"]
)
def test_template_exclusion_and_removal(campus, issuer, service, grant, action):
    sid = campus["student_id"]
    enroll(service, sid)
    if action == "manual":
        issuer.public.unlink()
        with pytest.raises(ServiceError, match="confirmation_required"):
            service.remove(sid)
        service.remove(sid, confirmed=True)
    elif action == "archive":
        campus["students"].delete(sid, confirmed=True)
    elif action == "inactive":
        campus["students"].save(
            identifier=sid,
            student_number="SYN-001",
            full_name="Fixture",
            department_id=campus["department_id"],
            academic_year=1,
            status="inactive",
        )
    elif action == "department":
        campus["departments"].save("Synthetic Engineering", False, campus["department_id"])
        with pytest.raises(ServiceError, match="bio_empty"):
            service.begin_recognition(confirmed=True)
        return
    else:
        campus["consent"].record(
            sid, "granted" if action == "renewed" else "refused", explicit=True
        )
    assert service.review(sid) is None


def test_withdrawal_during_inference_cannot_publish_result(
    campus, issuer, service, grant, monkeypatch
):
    sid = campus["student_id"]
    enroll(service, sid)
    run = BiometricJob(1, service, service.begin_recognition(confirmed=True), None)
    original = SFace.embed

    def revoke(*args):
        out = original(*args)
        campus["consent"].record(sid, "withdrawn")
        return out

    monkeypatch.setattr(SFace, "embed", revoke)
    with pytest.raises(ServiceError, match="bio_empty"):
        match(service, run)


def test_failure_in_audit_trigger_rolls_back_withdrawal(campus, issuer, service, grant, database):
    sid = campus["student_id"]
    enroll(service, sid)
    with database.engine.begin() as con:
        con.exec_driver_sql("""CREATE TRIGGER reject_deletion_audit BEFORE INSERT ON audit_events
        WHEN NEW.action='biometric.deleted' BEGIN SELECT RAISE(ABORT,'test'); END""")
    with pytest.raises(ServiceError):
        campus["consent"].record(sid, "withdrawn")
    assert service.review(sid) is not None
    assert campus["consent"].eligibility(sid).valid_consent


def test_revoked_and_expired_sessions_are_denied(campus, issuer, service, grant):
    state = campus["auth"]._sessions[campus["handle"].token]
    state.last_seen = utcnow() - timedelta(hours=1)
    with pytest.raises(SessionExpired):
        service.prepare(campus["student_id"], confirmed=True)


def test_two_candidates_and_simultaneous_faces_have_independent_evidence():
    a, b, c = np.eye(128, dtype=np.float32)[:3]
    matcher = Matcher(OperatingPoint(0.65, 0.1, 3))
    for sample in range(3):
        result = matcher.update({1: a, 2: b, 3: c, 4: a + b, 5: None}, {101: a, 102: b})
        assert result[3].state == "bio_unknown" and result[3].student_id is None
        assert result[4].state == result[5].state == "bio_uncertain"
        assert result[1].student_id == (101 if sample == 2 else None)
        assert result[2].student_id == (102 if sample == 2 else None)
    assert matcher.update({1: b}, {101: a, 102: b})[1].student_id is None
    assert matcher.update({1: a, 2: a}, {101: a, 102: b})[1].state == "bio_uncertain"
    matcher.update({}, {101: a})
    assert matcher.update({1: a}, {101: a})[1].student_id is None


def test_dpapi_reopens_from_a_fresh_windows_process(campus, issuer, service, grant, database):
    enroll(service, campus["student_id"])
    script = """
import sys
from pathlib import Path
from sqlalchemy import select
from app.database.connection import Database
from app.database.models import BiometricTemplate
from app.biometrics.vault import unseal
db = Database(Path(sys.argv[1]))
with db.session() as session:
    data = unseal(session.scalar(select(BiometricTemplate)))
    if len(data) != 512:
        raise SystemExit(2)
db.close()
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(database.path)],
        capture_output=True,
        timeout=20,
        cwd=PROJECT_ROOT,
    )
    assert result.returncode == 0 and not result.stdout


def test_no_plaintext_fallback_when_dpapi_fails(campus, issuer, service, grant, monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise OSError("Sensitive details must stay private")

    monkeypatch.setattr(vault, "_dpapi", unavailable)
    with pytest.raises(ServiceError, match="^bio_key_error$"):
        enroll(service, campus["student_id"])
    assert service.review(campus["student_id"]) is None


def test_confirmation_cannot_be_replayed_after_deletion(campus, issuer, service, grant):
    sid = campus["student_id"]
    request = service.prepare(sid, confirmed=True)
    service.enroll(request, cartoon_face(), monotonic(), cancelled=lambda: False)
    service.remove(sid, confirmed=True)
    with pytest.raises(ServiceError, match="bio_expired"):
        service.enroll(request, cartoon_face(), monotonic(), cancelled=lambda: False)
    assert service.review(sid) is None


@pytest.mark.parametrize("event", ["revoked", "logout", "password", "session_timeout"])
def test_session_loss_denies_further_matching(campus, issuer, service, grant, event, monkeypatch):
    enroll(service, campus["student_id"])
    run = BiometricJob(1, service, service.begin_recognition(confirmed=True), None)
    auth, handle = campus["auth"], campus["handle"]
    if event == "revoked":
        campus["users"].revoke_sessions(auth.actor_id(handle))
    elif event == "logout":
        auth.logout(handle)
    elif event == "session_timeout":
        auth._sessions[handle.token].last_seen -= timedelta(hours=1)
    else:
        auth.change_password(handle, campus["password"], secrets.token_urlsafe(20))
    monkeypatch.setattr(SFace, "embed", lambda *_: pytest.fail("Unauthorized embedding"))
    with pytest.raises(SessionExpired):
        match(service, run)


def test_model_refuses_capture_if_approval_removed_before_embedding(
    campus, issuer, service, grant, monkeypatch
):
    original = YuNetDetector.detect_aligned

    def withdraw_authority(*args):
        issuer.public.unlink()
        return original(*args)

    monkeypatch.setattr(YuNetDetector, "detect_aligned", withdraw_authority)
    monkeypatch.setattr(SFace, "embed", lambda *_: pytest.fail("Unauthorized embedding"))
    with pytest.raises(ServiceError, match="bio_no_approval"):
        enroll(service, campus["student_id"])
    assert service.review(campus["student_id"]) is None


def test_authority_loss_during_gallery_load_blocks_probe(
    campus, issuer, service, grant, monkeypatch
):
    enroll(service, campus["student_id"])
    run = BiometricJob(1, service, service.begin_recognition(confirmed=True), None)
    original = vault.unseal

    def revoke(row):
        issuer.public.unlink()
        return original(row)

    monkeypatch.setattr(vault, "unseal", revoke)
    monkeypatch.setattr(SFace, "embed", lambda *_: pytest.fail("Unauthorized embedding"))
    with pytest.raises(ServiceError, match="bio_no_approval"):
        match(service, run)
