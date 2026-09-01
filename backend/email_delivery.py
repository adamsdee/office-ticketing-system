import smtplib
from datetime import timedelta
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .models import EmailOutbox, utcnow


def deliver_outbox(db: Session, settings: Settings, limit: int = 50) -> dict[str, int]:
  if not settings.smtp_host or not settings.smtp_from_email:
    return {"sent": 0, "failed": 0, "skipped": 1}
  rows = list(db.scalars(select(EmailOutbox).where(
    EmailOutbox.sent_at.is_(None), EmailOutbox.available_at <= utcnow(), EmailOutbox.attempts < 8,
  ).order_by(EmailOutbox.created_at).limit(limit)))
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
      item.last_error = None
      result["sent"] += 1
    except Exception as exc:
      item.attempts += 1
      item.last_error = str(exc)[:2000]
      item.available_at = utcnow() + timedelta(minutes=min(60, 2 ** item.attempts))
      result["failed"] += 1
    db.commit()
  return result
