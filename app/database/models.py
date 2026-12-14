"""Display preferences and university records. Migrations preserve existing data."""

from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class AppSettings(Base):
    __tablename__ = "app_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_app_settings_singleton"),
        CheckConstraint("language IN ('en', 'ar')", name="ck_app_settings_language"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    language: Mapped[str] = mapped_column(String(2), nullable=False)
    demo_mode: Mapped[bool] = mapped_column(Boolean, nullable=False)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('administrator', 'instructor')", name="ck_user_role"),
        CheckConstraint("length(trim(username)) >= 3", name="ck_username_length"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    full_name: Mapped[str] = mapped_column(String(160))
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    password_version: Mapped[int] = mapped_column(default=1)
    failed_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class Department(Base):
    __tablename__ = "departments"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_department_name"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    name_key: Mapped[str] = mapped_column(String(160), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("academic_year BETWEEN 1 AND 8", name="ck_student_year"),
        CheckConstraint("status IN ('active', 'inactive', 'graduated')", name="ck_student_status"),
        CheckConstraint("length(trim(student_number)) > 0", name="ck_student_number"),
        CheckConstraint("length(trim(full_name)) > 0", name="ck_student_name"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    student_number: Mapped[str] = mapped_column(String(40), unique=True)
    full_name: Mapped[str] = mapped_column(String(160), index=True)
    name_key: Mapped[str] = mapped_column(String(160), index=True)
    email: Mapped[str | None] = mapped_column(String(254))
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), index=True
    )
    academic_year: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(16), default="active")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("academic_year BETWEEN 1 AND 8", name="ck_course_year"),
        CheckConstraint("length(trim(code)) > 0", name="ck_course_code"),
        CheckConstraint("length(trim(name)) > 0", name="ck_course_name"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    name_key: Mapped[str] = mapped_column(String(160), index=True)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), index=True
    )
    academic_year: Mapped[int] = mapped_column(Integer, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    instructor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class Lecture(Base):
    __tablename__ = "lectures"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_lecture_times"),
        CheckConstraint(
            "status IN ('scheduled', 'completed', 'cancelled')", name="ck_lecture_status"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"), index=True
    )
    instructor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    lecture_date: Mapped[date] = mapped_column(Date, index=True)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    classroom: Mapped[str] = mapped_column(String(80))
    classroom_key: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[str] = mapped_column(String(16), default="scheduled")
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "course_id", name="uq_enrollment"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), index=True
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"), index=True
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime)


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    __table_args__ = (
        CheckConstraint("status IN ('granted', 'refused', 'withdrawn')", name="ck_consent_status"),
        CheckConstraint(
            "(status = 'granted' AND consent_at IS NOT NULL AND withdrawn_at IS NULL) OR "
            "(status = 'refused' AND consent_at IS NULL AND withdrawn_at IS NULL) OR "
            "(status = 'withdrawn' AND consent_at IS NOT NULL AND withdrawn_at IS NOT NULL)",
            name="ck_consent_timestamps",
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(16))
    purpose: Mapped[str] = mapped_column(String(120), index=True)
    policy_version: Mapped[str] = mapped_column(String(40))
    recorded_at: Mapped[datetime] = mapped_column(DateTime)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    notes: Mapped[str] = mapped_column(Text, default="")


class BiometricTemplate(Base):
    __tablename__ = "biometric_templates"
    __table_args__ = (
        CheckConstraint("length(nonce) = 12", name="ck_template_nonce"),
        CheckConstraint("length(ciphertext) = 528", name="ck_template_ciphertext"),
        CheckConstraint("length(protected_key) > 32", name="ck_template_key"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), unique=True
    )
    consent_id: Mapped[int] = mapped_column(
        ForeignKey("consent_records.id", ondelete="RESTRICT"), unique=True
    )
    enrolled_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime)
    model_version: Mapped[str] = mapped_column(String(100))
    approval_ref: Mapped[str] = mapped_column(String(80))
    protected_key: Mapped[bytes] = mapped_column(LargeBinary)
    nonce: Mapped[bytes] = mapped_column(LargeBinary)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEpoch(Base):
    __tablename__ = "security_epoch"
    __table_args__ = (CheckConstraint("id = 1", name="ck_epoch_singleton"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    revision: Mapped[int]


class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        CheckConstraint("grace_minutes BETWEEN 0 AND 180", name="ck_grace_minutes"),
        CheckConstraint("(closed_at IS NULL) = (closed_by IS NULL)", name="ck_session_close"),
    )
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("lectures.id", ondelete="RESTRICT"), primary_key=True
    )
    opened_at: Mapped[datetime]
    opened_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    closed_at: Mapped[datetime | None]
    closed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    grace_minutes: Mapped[int]
    count_excused: Mapped[bool]


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("lecture_id", "student_id", name="uq_attendance_lecture_student"),
        CheckConstraint(
            "status IN ('present','late','excused','absent','voided')", name="ck_mark_status"
        ),
        CheckConstraint("source IN ('manual','review','correction')", name="ck_mark_source"),
        CheckConstraint("version >= 1", name="ck_mark_version"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("attendance_sessions.lecture_id", ondelete="RESTRICT")
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(16), index=True)
    source: Mapped[str] = mapped_column(String(16))
    attendance_time: Mapped[time | None]
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
    responsible_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    version: Mapped[int]


class AttendanceReview(Base):
    __tablename__ = "attendance_reviews"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('manual','unknown','uncertain','recognized')", name="ck_review_kind"
        ),
        CheckConstraint(
            "decision IN ('pending','confirmed','rejected','corrected')", name="ck_review_decision"
        ),
        CheckConstraint(
            "(decision='pending')=(decided_at IS NULL) "
            "AND (decided_by IS NULL)=(decided_at IS NULL)",
            name="ck_review_time",
        ),
        CheckConstraint(
            "(decision IN ('confirmed','corrected'))=(record_id IS NOT NULL)",
            name="ck_review_result",
        ),
        Index(
            "uq_pending_student",
            "lecture_id",
            "student_id",
            unique=True,
            sqlite_where=text("decision='pending'"),
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_id: Mapped[int] = mapped_column(
        ForeignKey("attendance_sessions.lecture_id", ondelete="RESTRICT"), index=True
    )
    student_id: Mapped[int | None] = mapped_column(ForeignKey("students.id", ondelete="RESTRICT"))
    event_id: Mapped[str | None] = mapped_column(String(36), unique=True)
    kind: Mapped[str] = mapped_column(String(16))
    proposed: Mapped[str | None] = mapped_column(String(16))
    attendance_time: Mapped[time | None]
    created_at: Mapped[datetime]
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    decision: Mapped[str] = mapped_column(String(16), index=True)
    reason: Mapped[str] = mapped_column(String(500))
    decided_at: Mapped[datetime | None]
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    record_id: Mapped[int | None] = mapped_column(
        ForeignKey("attendance_records.id", ondelete="RESTRICT")
    )


class AttendanceChange(Base):
    __tablename__ = "attendance_changes"
    __table_args__ = (
        UniqueConstraint("record_id", "version", name="uq_mark_change"),
        CheckConstraint("version = 1 OR length(trim(reason)) > 0", name="ck_correction_reason"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("attendance_records.id", ondelete="RESTRICT"))
    version: Mapped[int]
    status: Mapped[str] = mapped_column(String(16))
    source: Mapped[str] = mapped_column(String(16))
    attendance_time: Mapped[time | None]
    changed_at: Mapped[datetime]
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reason: Mapped[str] = mapped_column(String(500))
