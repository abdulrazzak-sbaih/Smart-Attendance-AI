from sqlalchemy import select

from app.database.models import AuditEvent, User
from app.services.base import SecuredService


class AuditService(SecuredService):
    def list(self, search: str = "", limit: int = 500, offset: int = 0) -> list[dict]:
        with self.operation("audit.view", admin=True) as (session, _):
            query = select(AuditEvent, User.username).outerjoin(User, AuditEvent.user_id == User.id)
            if search:
                query = query.where(AuditEvent.action.contains(search.strip(), autoescape=True))
            query = (
                query.order_by(AuditEvent.id.desc())
                .limit(max(1, min(limit, 500)))
                .offset(max(0, offset))
            )
            return [
                dict(
                    id=r.id,
                    timestamp=r.timestamp,
                    user_id=r.user_id,
                    actor=name or "—",
                    action=r.action,
                    entity_type=r.entity_type,
                    entity_id=r.entity_id,
                    details=r.details,
                )
                for r, name in session.execute(query)
            ]
