"""attendance and review"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


EPOCH_EVENTS = {
    "consent": "INSERT ON consent_records",
    "removed": "DELETE ON biometric_templates",
    "added": "INSERT ON biometric_templates",
    "student": "UPDATE OF status, archived, student_number, full_name, department_id ON students",
    "department": "UPDATE OF active ON departments",
}


def upgrade() -> None:
    op.create_table(
        "security_epoch",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_epoch_singleton"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "attendance_sessions",
        sa.Column("lecture_id", sa.Integer(), nullable=False),
        sa.Column("opened_at", sa.DateTime(), nullable=False),
        sa.Column("opened_by", sa.Integer(), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("closed_by", sa.Integer(), nullable=True),
        sa.Column("grace_minutes", sa.Integer(), nullable=False),
        sa.Column("count_excused", sa.Boolean(), nullable=False),
        sa.CheckConstraint("(closed_at IS NULL) = (closed_by IS NULL)", name="ck_session_close"),
        sa.CheckConstraint("grace_minutes BETWEEN 0 AND 180", name="ck_grace_minutes"),
        sa.ForeignKeyConstraint(["closed_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["lecture_id"], ["lectures.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["opened_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("lecture_id"),
    )
    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lecture_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("attendance_time", sa.Time(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("responsible_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint("source IN ('manual','review','correction')", name="ck_mark_source"),
        sa.CheckConstraint(
            "status IN ('present','late','excused','absent','voided')", name="ck_mark_status"
        ),
        sa.CheckConstraint("version >= 1", name="ck_mark_version"),
        sa.ForeignKeyConstraint(
            ["lecture_id"], ["attendance_sessions.lecture_id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["responsible_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lecture_id", "student_id", name="uq_attendance_lecture_student"),
    )
    with op.batch_alter_table("attendance_records", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_attendance_records_status"), ["status"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_attendance_records_student_id"), ["student_id"], unique=False
        )

    op.create_table(
        "attendance_changes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("record_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("attendance_time", sa.Time(), nullable=True),
        sa.Column("changed_at", sa.DateTime(), nullable=False),
        sa.Column("changed_by", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.CheckConstraint("version = 1 OR length(trim(reason)) > 0", name="ck_correction_reason"),
        sa.ForeignKeyConstraint(["changed_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["record_id"], ["attendance_records.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("record_id", "version", name="uq_mark_change"),
    )
    op.create_table(
        "attendance_reviews",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lecture_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=True),
        sa.Column("event_id", sa.String(length=36), nullable=True),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("proposed", sa.String(length=16), nullable=True),
        sa.Column("attendance_time", sa.Time(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
        sa.Column("decided_by", sa.Integer(), nullable=True),
        sa.Column("record_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(decision IN ('confirmed','corrected'))=(record_id IS NOT NULL)",
            name="ck_review_result",
        ),
        sa.CheckConstraint(
            "(decision='pending')=(decided_at IS NULL) "
            "AND (decided_by IS NULL)=(decided_at IS NULL)",
            name="ck_review_time",
        ),
        sa.CheckConstraint(
            "decision IN ('pending','confirmed','rejected','corrected')", name="ck_review_decision"
        ),
        sa.CheckConstraint(
            "kind IN ('manual','unknown','uncertain','recognized')", name="ck_review_kind"
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["decided_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["lecture_id"], ["attendance_sessions.lecture_id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["record_id"], ["attendance_records.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    with op.batch_alter_table("attendance_reviews", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_attendance_reviews_decision"), ["decision"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_attendance_reviews_lecture_id"), ["lecture_id"], unique=False
        )
        batch_op.create_index(
            "uq_pending_student",
            ["lecture_id", "student_id"],
            unique=True,
            sqlite_where=sa.text("decision='pending'"),
        )

    op.execute("INSERT INTO security_epoch(id,revision) VALUES(1,0)")
    for name, event in EPOCH_EVENTS.items():
        op.execute(f"""CREATE TRIGGER epoch_{name} AFTER {event}
            BEGIN UPDATE security_epoch SET revision=revision+1 WHERE id=1; END""")
    for table in ("sessions", "records", "reviews", "changes"):
        op.execute(f"""CREATE TRIGGER protect_{table} BEFORE DELETE ON attendance_{table}
            BEGIN SELECT RAISE(ABORT,'attendance history protected'); END""")
    for table, condition in (
        ("changes", "1"),
        (
            "sessions",
            "OLD.closed_at IS NOT NULL OR NEW.closed_at IS NULL OR "
            "NEW.lecture_id!=OLD.lecture_id OR NEW.opened_by!=OLD.opened_by OR "
            "NEW.opened_at!=OLD.opened_at OR NEW.grace_minutes!=OLD.grace_minutes OR "
            "NEW.count_excused!=OLD.count_excused",
        ),
        (
            "reviews",
            "OLD.decision!='pending' OR NEW.decision='pending' OR "
            "OLD.lecture_id!=NEW.lecture_id OR OLD.student_id IS NOT NEW.student_id OR "
            "OLD.created_by!=NEW.created_by OR OLD.kind!=NEW.kind OR "
            "OLD.proposed IS NOT NEW.proposed OR OLD.event_id IS NOT NEW.event_id",
        ),
        (
            "records",
            "NEW.version!=OLD.version+1 OR NEW.student_id!=OLD.student_id "
            "OR NEW.lecture_id!=OLD.lecture_id OR NEW.created_at!=OLD.created_at",
        ),
    ):
        op.execute(f"""CREATE TRIGGER lock_{table} BEFORE UPDATE ON attendance_{table}
            WHEN {condition} BEGIN SELECT RAISE(ABORT,'immutable decision'); END""")
    op.execute("""CREATE TRIGGER attendance_lecture_lock BEFORE UPDATE ON lectures
        WHEN EXISTS (SELECT 1 FROM attendance_sessions a WHERE a.lecture_id=OLD.id AND
         (NEW.course_id!=OLD.course_id OR NEW.lecture_date!=OLD.lecture_date
          OR NEW.instructor_id!=OLD.instructor_id OR NEW.start_time!=OLD.start_time
          OR NEW.end_time!=OLD.end_time OR NEW.status='cancelled'
          OR (NEW.status='completed' AND a.closed_at IS NULL)))
        BEGIN SELECT RAISE(ABORT,'lecture has attendance'); END""")
    op.execute("""CREATE TRIGGER attendance_enrolled BEFORE INSERT ON attendance_records
        WHEN NOT EXISTS (SELECT 1 FROM enrollments e JOIN lectures l ON l.course_id=e.course_id
           JOIN students s ON e.student_id=s.id WHERE l.id=NEW.lecture_id AND e.active=1
           AND s.id=NEW.student_id AND s.archived=0 AND s.status='active')
        BEGIN SELECT RAISE(ABORT,'active enrollment required'); END""")


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM attendance_sessions")):
        raise RuntimeError("Cannot downgrade a database with attendance history.")
    for name in EPOCH_EVENTS:
        op.execute(f"DROP TRIGGER epoch_{name}")
    op.execute("DROP TRIGGER attendance_lecture_lock")
    with op.batch_alter_table("attendance_reviews", schema=None) as batch_op:
        batch_op.drop_index("uq_pending_student", sqlite_where=sa.text("decision='pending'"))
        batch_op.drop_index(batch_op.f("ix_attendance_reviews_lecture_id"))
        batch_op.drop_index(batch_op.f("ix_attendance_reviews_decision"))

    op.drop_table("attendance_reviews")
    op.drop_table("attendance_changes")
    with op.batch_alter_table("attendance_records", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_attendance_records_student_id"))
        batch_op.drop_index(batch_op.f("ix_attendance_records_status"))

    op.drop_table("attendance_records")
    op.drop_table("attendance_sessions")
    op.drop_table("security_epoch")
