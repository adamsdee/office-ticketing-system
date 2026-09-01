from fastapi import Request
from sqlalchemy.orm import Session

from .models import AuditEvent, User


def record_audit(
  db: Session,
  request: Request,
  actor: User | None,
  action: str,
  entity_type: str,
  entity_id: str | None,
  before: dict | None = None,
  after: dict | None = None,
) -> AuditEvent:
  event = AuditEvent(
    actor_id=actor.id if actor else None,
    action=action,
    entity_type=entity_type,
    entity_id=entity_id,
    before=before,
    after=after,
    request_id=getattr(request.state, "request_id", "unknown"),
    ip_address=request.client.host if request.client else None,
    user_agent=request.headers.get("user-agent", "")[:512],
  )
  db.add(event)
  return event
