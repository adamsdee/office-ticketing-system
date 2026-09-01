import smtplib
from datetime import timedelta
from email.message import EmailMessage
from uuid import uuid4

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from .config import Settings
from .models import EmailOutbox, utcnow


def _claim_outbox(db: Session, worker_id: str, limit: int, claim_timeout: timedelta) -> list[EmailOutbox]:
  now = utcnow()
  stale_before = now - claim_timeout
  candidates = list(db.scalars(select(EmailOutbox.id).where(
    EmailOutbox.sent_at.is_(None), EmailOutbox.available_at <= now, EmailOutbox.attempts < 8,
    or_(EmailOutbox.claimed_at.is_(None), EmailOutbox.claimed_at <= stale_before),
  ).order_by(EmailOutbox.created_at).limit(limit * 2)))
  claimed_ids: list[str] = []
  for item_id in candidates:
    claimed = db.execute(update(EmailOutbox).where(
      EmailOutbox.id == item_id, EmailOutbox.sent_at.is_(None), EmailOutbox.attempts < 8,
      or_(EmailOutbox.claimed_at.is_(None), EmailOutbox.claimed_at <= stale_before),
    ).values(claimed_at=now, claimed_by=worker_id))
    if claimed.rowcount:
      claimed_ids.append(item_id)
    if len(claimed_ids) >= limit:
      break
  db.commit()
  if not claimed_ids:
    return []
  return list(db.scalars(select(EmailOutbox).where(EmailOutbox.id.in_(claimed_ids)).order_by(EmailOutbox.created_at)))


def deliver_outbox(db: Session, settings: Settings, limit: int = 50, *, worker_id: str | None = None) -> dict[str, int]:
  if not settings.smtp_host or not settings.smtp_from_email:
    return {"sent": 0, "failed": 0, "skipped": 1}
  worker_id = worker_id or f"email-{uuid4().hex}"
  rows = _claim_outbox(db, worker_id, limit, timedelta(minutes=10))
  result = {"sent": 0, "failed": 0, "skipped": 0}
  for item in rows:
    message = EmailMessage()
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    message["To"] = item.recipient
    message["Subject"] = item.subject
    message.set_content(item.text_body)
    try:
      with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as client:
        if settings.smtp_use_tls:
          client.starttls()
        if settings.smtp_username:
          client.login(settings.smtp_username, settings.smtp_password or "")
        client.send_message(message)
      item.sent_at = utcnow()
      item.claimed_at = None
      item.claimed_by = None
      item.last_error = None
      result["sent"] += 1
    except Exception as exc:
      item.attempts += 1
      item.last_error = str(exc)[:2000]
      item.available_at = utcnow() + timedelta(minutes=min(60, 2 ** item.attempts))
      item.claimed_at = None
      item.claimed_by = None
      result["failed"] += 1
    db.commit()
  return result
