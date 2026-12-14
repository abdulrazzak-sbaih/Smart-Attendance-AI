"""Append-only consent history, independent of any biometric collection capability."""

from dataclasses import dataclass

from sqlalchemy import select

from app.biometrics.invalidation import invalidate
from app.biometrics.policy import POLICY_VERSION, PURPOSE, authorize
from app.core.errors import ServiceError
from app.core.security import required, utcnow
from app.database.models import BiometricTemplate, ConsentRecord, Department, Student, User
from app.services.audit import record_event
from app.services.base import SecuredService


def current_grant(session, student_id, purpose=PURPOSE, policy_version=POLICY_VERSION):
    student = session.get(Student, student_id)
    if not student or student.archived or student.status != "active":
        return None
    if not session.get(Department, student.department_id).active:
        return None
    latest = session.scalar(
        select(ConsentRecord)
        .where(ConsentRecord.student_id == student_id, ConsentRecord.purpose == purpose)
        .order_by(ConsentRecord.id.desc())
        .limit(1)
    )
    if (
        latest
        and latest.status == "granted"
        and latest.consent_at is not None
        and latest.policy_version == policy_version
    ):
        return latest
    return None


@dataclass(frozen=True)
class BiometricEligibility:
    valid_consent: bool
    enrollment_enabled: bool = False
    reason: str = "biometrics_disabled"


class ConsentService(SecuredService):
    def list(self, student_id: int | None = None) -> list[dict]:
        with self.operation("consent.view", admin=True) as (session, _):
            query = (
                select(ConsentRecord, Student.student_number, User.username)
                .join(Student)
                .join(User, ConsentRecord.recorded_by == User.id)
            )
            if student_id:
                query = query.where(ConsentRecord.student_id == student_id)
            return [
                dict(
                    id=r.id,
                    student_id=r.student_id,
                    student_number=number,
                    status=r.status,
                    purpose=r.purpose,
                    policy_version=r.policy_version,
                    recorded_at=r.recorded_at,
                    consent_at=r.consent_at,
                    withdrawn_at=r.withdrawn_at,
                    recorded_by=actor,
                    notes=r.notes,
                )
                for r, number, actor in session.execute(query.order_by(ConsentRecord.id.desc()))
            ]

    def record(
        self,
        student_id: int,
        status: str,
        *,
        explicit: bool = False,
        purpose: str = PURPOSE,
        policy_version: str = POLICY_VERSION,
        notes: str = "",
    ) -> int:
        with self.operation("consent.manage", admin=True, write=True) as (session, actor):
            student = self.get(session, Student, student_id)
            purpose, policy_version = required(purpose, 120), required(policy_version, 40)
            if (
                status not in {"granted", "refused", "withdrawn"}
                or not isinstance(notes, str)
                or len(notes) > 1000
            ):
                raise ServiceError("invalid_input")
            if status == "granted" and explicit is not True:
                raise ServiceError("explicit_consent_required")
            if status == "granted" and (
                student.archived
                or student.status != "active"
                or not session.get(Department, student.department_id).active
            ):
                raise ServiceError("inactive_dependency")
            latest = session.scalar(
                select(ConsentRecord)
                .where(ConsentRecord.student_id == student_id, ConsentRecord.purpose == purpose)
                .order_by(ConsentRecord.id.desc())
                .limit(1)
            )
            now = utcnow()
            consent_at = now if status == "granted" else None
            if status == "withdrawn":
                if not latest or latest.status != "granted":
                    raise ServiceError("no_active_consent")
                consent_at, policy_version = latest.consent_at, latest.policy_version
            row = ConsentRecord(
                student_id=student_id,
                status=status,
                purpose=purpose,
                policy_version=policy_version,
                recorded_at=now,
                consent_at=consent_at,
                withdrawn_at=now if status == "withdrawn" else None,
                recorded_by=actor.id,
                notes=notes.strip(),
            )
            session.add(row)
            session.flush()
            record_event(
                session,
                actor.id,
                f"consent.{status}",
                "consent",
                row.id,
                student_id=student_id,
                status=status,
            )
            recorded_id = row.id
        if purpose == PURPOSE:
            invalidate(self.database.path)
        return recorded_id

    def eligibility(
        self, student_id: int, purpose: str = PURPOSE, policy_version: str = POLICY_VERSION
    ) -> BiometricEligibility:
        with self.operation("consent.eligibility", admin=True) as (session, actor):
            self.get(session, Student, student_id)
            valid = current_grant(session, student_id, purpose, policy_version) is not None
            if not valid or purpose != PURPOSE or policy_version != POLICY_VERSION:
                return BiometricEligibility(valid, False, "bio_no_consent")
            try:
                authorize(self.database.path.parent, actor.username)
            except ServiceError as exc:
                return BiometricEligibility(True, False, exc.code)
            if session.scalar(
                select(BiometricTemplate.id).where(BiometricTemplate.student_id == student_id)
            ):
                return BiometricEligibility(True, False, "bio_exists")
            return BiometricEligibility(True, True, "bio_eligible")
