"""Add encrypted, consent-bound templates without changing existing rows."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = depends_on = None


def upgrade():
    op.create_table(
        "biometric_templates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "student_id",
            sa.Integer,
            sa.ForeignKey("students.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "consent_id",
            sa.Integer,
            sa.ForeignKey("consent_records.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "enrolled_by",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("enrolled_at", sa.DateTime, nullable=False),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("approval_ref", sa.String(80), nullable=False),
        sa.Column("protected_key", sa.LargeBinary, nullable=False),
        sa.Column("nonce", sa.LargeBinary, nullable=False),
        sa.Column("ciphertext", sa.LargeBinary, nullable=False),
        sa.CheckConstraint("length(nonce) = 12", name="ck_template_nonce"),
        sa.CheckConstraint("length(ciphertext) = 528", name="ck_template_ciphertext"),
        sa.CheckConstraint("length(protected_key) > 32", name="ck_template_key"),
        sqlite_autoincrement=True,
    )
    op.execute("""
        CREATE TRIGGER biometric_require_grant BEFORE INSERT ON biometric_templates
        WHEN NOT EXISTS (
          SELECT 1 FROM consent_records r JOIN students s ON r.student_id=s.id
          JOIN departments d ON d.id=s.department_id
          WHERE r.id=NEW.consent_id AND r.student_id=NEW.student_id
            AND r.purpose='attendance_face_recognition' AND r.policy_version='1.0'
            AND r.status='granted' AND r.consent_at IS NOT NULL
            AND s.status='active' AND s.archived=0 AND d.active=1
            AND NOT EXISTS (SELECT 1 FROM consent_records n
              WHERE n.student_id=s.id AND n.purpose=r.purpose AND n.id>r.id))
        BEGIN SELECT RAISE(ABORT, 'current consent required'); END
    """)
    op.execute("""
        CREATE TRIGGER biometric_no_update BEFORE UPDATE ON biometric_templates
        BEGIN SELECT RAISE(ABORT, 'remove before re-enrollment'); END
    """)
    # Any new decision supersedes the exact grant, even if it is another grant.
    op.execute("""
        CREATE TRIGGER biometric_supersede AFTER INSERT ON consent_records
        WHEN NEW.purpose='attendance_face_recognition'
        BEGIN
          INSERT INTO audit_events(timestamp,user_id,action,entity_type,entity_id,details)
          SELECT CURRENT_TIMESTAMP,NEW.recorded_by,'biometric.deleted','student',student_id,
                 '{"reason":"consent_superseded"}'
          FROM biometric_templates WHERE student_id=NEW.student_id;
          DELETE FROM biometric_templates WHERE student_id=NEW.student_id;
        END
    """)


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM biometric_templates")):
        raise RuntimeError("Remove biometric templates through the authorized service first.")
    for trigger in ("biometric_supersede", "biometric_no_update", "biometric_require_grant"):
        op.execute(f"DROP TRIGGER {trigger}")
    op.drop_table("biometric_templates")
