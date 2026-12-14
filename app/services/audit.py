"""Audit entries commit atomically with administrative changes."""

import json

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.database.models import AuditEvent

SAFE_KEYS = {
    "fields",
    "reason",
    "status",
    "course_id",
    "student_id",
    "role",
    "lecture_id",
    "version",
    "record_id",
    "grace_minutes",
    "count_excused",
    "format",
    "row_count",
}


def record_event(
    session: Session,
    actor: int | None,
    action: str,
    entity: str,
    entity_id: int | None = None,
    **details: object,
) -> None:
    if not details.keys() <= SAFE_KEYS:
        raise ValueError("Unsupported audit metadata")
    session.add(
        AuditEvent(
            timestamp=utcnow(),
            user_id=actor,
            action=action,
            entity_type=entity,
            entity_id=entity_id,
            details=json.dumps(details, ensure_ascii=False),
        )
    )
