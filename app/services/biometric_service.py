"""Administrator-only template operations, with live consent and institutional checks."""

from dataclasses import dataclass, field
from threading import Lock
from time import monotonic

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.biometrics import policy, vault
from app.biometrics.invalidation import invalidate
from app.core.errors import ServiceError
from app.core.security import utcnow
from app.database.models import BiometricTemplate, ConsentRecord, Department, Student
from app.services.audit import record_event
from app.services.base import SecuredService
from app.services.consent_service import current_grant


@dataclass(frozen=True)
class EnrollmentRequest:
    student_id: int
    grant_id: int
    approval_ref: str
    requested_at: float


@dataclass(frozen=True)
class DisplayMatch:
    state: str
    identity: str = field(default="", repr=False)


def delete_template(session, actor, student_id, reason):
    row = session.scalar(
        select(BiometricTemplate).where(BiometricTemplate.student_id == student_id)
    )
    if row is None:
        return False
    session.delete(row)
    record_event(session, actor.id, "biometric.deleted", "student", student_id, reason=reason)
    return True


def _authorized_rows(session, reference):
    later = aliased(ConsentRecord)
    latest = (
        select(func.max(later.id))
        .where(later.student_id == Student.id, later.purpose == policy.PURPOSE)
        .correlate(Student)
        .scalar_subquery()
    )
    query = (
        select(BiometricTemplate, Student)
        .join(Student, Student.id == BiometricTemplate.student_id)
        .join(Department, Department.id == Student.department_id)
        .join(ConsentRecord, ConsentRecord.id == BiometricTemplate.consent_id)
        .where(
            Student.status == "active",
            Student.archived.is_(False),
            Department.active.is_(True),
            ConsentRecord.id == latest,
            ConsentRecord.student_id == Student.id,
            ConsentRecord.status == "granted",
            ConsentRecord.consent_at.is_not(None),
            ConsentRecord.policy_version == policy.POLICY_VERSION,
            BiometricTemplate.model_version == policy.MODEL_VERSION,
            BiometricTemplate.approval_ref == reference,
        )
        .order_by(BiometricTemplate.id)
    )
    return session.execute(query).all()


class BiometricService(SecuredService):
    def __init__(self, auth, handle):
        super().__init__(auth, handle)
        self._lock = Lock()
        self._pending = None

    def cancel_capture(self):
        with self._lock:
            self._pending = None

    def _approval(self, actor, *, recognition=False):
        return policy.authorize(self.database.path.parent, actor.username, recognition=recognition)

    def review(self, student_id):
        with self.operation("biometric.review", admin=True, write=True) as (session, actor):
            self.get(session, Student, student_id)
            row = session.scalar(
                select(BiometricTemplate).where(BiometricTemplate.student_id == student_id)
            )
            record_event(session, actor.id, "biometric.reviewed", "student", student_id)
            if row is None:
                return None
            return dict(
                model=row.model_version,
                consent_id=row.consent_id,
                enrolled_at=row.enrolled_at,
                enrolled_by=row.enrolled_by,
                approval_ref=row.approval_ref,
            )

    def remove(self, student_id, *, confirmed=False):
        with self.operation("biometric.remove", admin=True, write=True) as (session, actor):
            if confirmed is not True:
                raise ServiceError("confirmation_required")
            if not delete_template(session, actor, student_id, "admin_removed"):
                raise ServiceError("bio_no_template")
        invalidate(self.database.path)

    def _eligible(self, session, actor, student_id):
        approval = self._approval(actor)
        grant = current_grant(session, student_id)
        if not grant:
            raise ServiceError("bio_no_consent")
        if session.scalar(
            select(BiometricTemplate.id).where(BiometricTemplate.student_id == student_id)
        ):
            raise ServiceError("bio_exists")
        return grant.id, approval.reference

    def prepare(self, student_id, *, confirmed=False):
        with self.operation("biometric.prepare", admin=True, write=True) as (session, actor):
            if confirmed is not True:
                raise ServiceError("confirmation_required")
            grant, reference = self._eligible(session, actor, student_id)
            record_event(session, actor.id, "biometric.requested", "student", student_id)
            request = EnrollmentRequest(student_id, grant, reference, monotonic())
        with self._lock:
            self._pending = request
        return request

    def enroll(self, request, frame, captured_at, *, cancelled):
        """One fresh frame per explicit request. Never accept a caller-supplied vector."""

        def verify(session, actor):
            if (
                cancelled()
                or captured_at < request.requested_at
                or captured_at > monotonic()
                or monotonic() - request.requested_at > 5
            ):
                raise ServiceError("bio_expired")
            if self._eligible(session, actor, request.student_id) != (
                request.grant_id,
                request.approval_ref,
            ):
                raise ServiceError("bio_expired")

        with self.operation("biometric.capture", admin=True, refresh=False) as (session, actor):
            with self._lock:
                if request is None or request is not self._pending:
                    raise ServiceError("bio_expired")
                self._pending = None
            verify(session, actor)
        from app.biometrics.embedding import SFace
        from app.vision.detector import YuNetDetector
        from app.vision.quality import assess_quality
        from app.vision.types import DetectionConfig

        # Repeat detection with fixed quality settings independent of preview tuning.
        config = DetectionConfig()
        detector = YuNetDetector(config)
        try:
            boxes, landmarks = detector.detect_aligned(frame)
        finally:
            detector.close()
        if len(boxes) != 1:
            raise ServiceError("bio_one_face")
        box = boxes[0]
        if assess_quality(frame, box, config).issues:
            raise ServiceError("bio_quality")
        net = SFace()
        with self.operation("biometric.sample", admin=True, refresh=False) as (session, actor):
            verify(session, actor)
        vector = net.embed(frame, landmarks.get(box))
        with self.operation("biometric.enroll", admin=True, write=True, refresh=False) as (
            session,
            actor,
        ):
            verify(session, actor)
            row = BiometricTemplate(
                student_id=request.student_id,
                consent_id=request.grant_id,
                approval_ref=request.approval_ref,
                enrolled_at=utcnow(),
                enrolled_by=actor.id,
                model_version=policy.MODEL_VERSION,
            )
            vault.seal(row, vector.astype("<f4").tobytes())
            if cancelled():
                raise ServiceError("bio_expired")
            session.add(row)
            session.flush()
            record_event(session, actor.id, "biometric.enrolled", "student", request.student_id)

    def begin_recognition(self, *, confirmed=False):
        with self.operation("biometric.start", admin=True, write=True) as (session, actor):
            if confirmed is not True:
                raise ServiceError("confirmation_required")
            approval = self._approval(actor, recognition=True)
            self._rows(session, approval)
            record_event(session, actor.id, "biometric.started", "recognition")
            return approval

    @staticmethod
    def _rows(session, approval):
        rows = _authorized_rows(session, approval.reference)
        if not rows:
            raise ServiceError("bio_empty")
        if len(rows) > approval.gallery_limit:
            raise ServiceError("bio_gallery_limit")
        return rows

    def recognize(self, run, frame, visible, landmarks, captured_at):
        """Recheck authorization around inference. Only validated labels leave this method."""
        import numpy as np

        from app.biometrics.embedding import SFace, normalized
        from app.biometrics.matching import Matcher
        from app.vision.quality import assess_quality
        from app.vision.types import MAX_RESULT_AGE, DetectionConfig

        approval = run.approval

        with self.operation("biometric.match", admin=True, refresh=False) as (session, actor):
            if self._approval(actor, recognition=True) != approval:
                raise ServiceError("bio_expired")
            rows = self._rows(session, approval)
            version = tuple(t.id for t, _ in rows)
            gallery = {
                t.student_id: normalized(np.frombuffer(vault.unseal(t), dtype="<f4"))
                for t, _ in rows
            }
        if run.cancelled.is_set():
            raise ServiceError("bio_expired")
        if run.net is None:
            run.net = SFace()
        if (
            run.version != version
            or captured_at - run.last_frame > MAX_RESULT_AGE
            or captured_at <= run.last_frame
        ):
            run.matcher = Matcher(approval.point)
        run.version, run.last_frame = version, captured_at
        config = DetectionConfig()
        probes = {}
        for track, box in visible:
            if run.cancelled.is_set():
                raise ServiceError("bio_expired")
            probes[track] = None
            if (
                box.confidence >= config.confidence
                and box in landmarks
                and not assess_quality(frame, box, config).issues
            ):
                # Loading a network and decrypting the gallery can take time. Check
                # each probe again in case authority changed during that work.
                with self.operation("biometric.probe", admin=True, refresh=False) as (_, actor):
                    if (
                        run.cancelled.is_set()
                        or self._approval(actor, recognition=True) != approval
                    ):
                        raise ServiceError("bio_expired")
                probes[track] = run.net.embed(frame, landmarks[box])
        decisions = run.matcher.update(probes, gallery)
        gallery.clear()
        with self.operation("biometric.result", admin=True, refresh=False) as (session, actor):
            if run.cancelled.is_set() or self._approval(actor, recognition=True) != approval:
                raise ServiceError("bio_expired")
            rows = self._rows(session, approval)
            if tuple(t.id for t, _ in rows) != version:
                raise ServiceError("bio_expired")
            people = {s.id: s for _, s in rows}
            display = {}
            for track, decision in decisions.items():
                identity = ""
                if decision.state == "bio_recognized":
                    student = people[decision.student_id]
                    identity = f"{student.full_name} · {student.student_number}"
                display[track] = DisplayMatch(decision.state, identity)
            return display
