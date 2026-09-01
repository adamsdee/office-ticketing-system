"""Prune expired transient authentication records without touching audit history."""

from datetime import timedelta

from sqlalchemy import delete, or_
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import LoginAttempt, PasswordResetToken, RateLimitEvent, SessionToken, utcnow


def cleanup_security_state(db: Session) -> dict[str, int]:
  now = utcnow()
  session_cutoff = now - timedelta(days=7)
  event_cutoff = now - timedelta(days=30)
  results = {
    "sessions": db.execute(delete(SessionToken).where(
      or_(
        SessionToken.expires_at < session_cutoff,
        SessionToken.revoked_at.is_not(None) & (SessionToken.revoked_at < session_cutoff),
      )
    )).rowcount,
    "password_resets": db.execute(delete(PasswordResetToken).where(
      PasswordResetToken.expires_at < session_cutoff,
    )).rowcount,
    "login_attempts": db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < event_cutoff)).rowcount,
    "rate_limit_events": db.execute(delete(RateLimitEvent).where(RateLimitEvent.created_at < event_cutoff)).rowcount,
  }
  db.commit()
  return results


def main() -> None:
  with SessionLocal() as db:
    result = cleanup_security_state(db)
  print("Security-state cleanup complete: " + ", ".join(f"{key}={value}" for key, value in result.items()))


if __name__ == "__main__":
  main()
