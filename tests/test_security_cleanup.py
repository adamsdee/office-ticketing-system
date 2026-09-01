import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models import AuditEvent, LoginAttempt, RateLimitEvent, SessionToken, User, utcnow
from backend.security import password_hasher
from scripts.cleanup_security_state import cleanup_security_state


class SecurityCleanupTests(unittest.TestCase):
  def test_prunes_only_expired_transient_records(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      path = Path(temp_dir) / "cleanup.db"
      engine = create_engine(f"sqlite:///{path.as_posix()}")
      Base.metadata.create_all(engine)
      sessions = sessionmaker(bind=engine, expire_on_commit=False)
      now = utcnow()
      with sessions.begin() as db:
        user = User(
          id="U-CLEAN", username="clean", email="clean@example.test", first_name="Clean", last_name="User",
          password_hash=password_hasher.hash("SecureCleanup123!"), role="user", department="IT", team="IT",
        )
        db.add(user)
        db.add_all([
          LoginAttempt(identity="old", ip_address="192.0.2.1", succeeded=False, created_at=now - timedelta(days=31)),
          LoginAttempt(identity="new", ip_address="192.0.2.2", succeeded=False, created_at=now),
          RateLimitEvent(action="password_reset", identity="old", ip_address="192.0.2.1", created_at=now - timedelta(days=31)),
          SessionToken(
            user_id=user.id, token_hash="a" * 64, csrf_hash="b" * 64,
            created_at=now - timedelta(days=20), expires_at=now - timedelta(days=8), last_seen_at=now - timedelta(days=8),
          ),
          AuditEvent(
            actor_id=user.id, action="security.test", entity_type="user", entity_id=user.id,
            request_id="test", created_at=now - timedelta(days=365),
          ),
        ])
      with sessions() as db:
        result = cleanup_security_state(db)
        self.assertEqual(result["sessions"], 1)
        self.assertEqual(result["login_attempts"], 1)
        self.assertEqual(result["rate_limit_events"], 1)
        self.assertEqual(db.scalar(select(func.count(LoginAttempt.id))), 1)
        self.assertEqual(db.scalar(select(func.count(AuditEvent.id))), 1)
      engine.dispose()


if __name__ == "__main__":
  unittest.main()
