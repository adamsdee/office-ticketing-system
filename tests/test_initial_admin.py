import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models import AuditEvent, User
from backend.security import verify_password
from scripts.create_initial_admin import create_initial_admin


class InitialAdminTests(unittest.TestCase):
  def setUp(self):
    self.temp_dir = tempfile.TemporaryDirectory()
    path = Path(self.temp_dir.name) / "bootstrap.db"
    self.engine = create_engine(f"sqlite:///{path.as_posix()}")
    Base.metadata.create_all(self.engine)
    self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

  def tearDown(self):
    self.engine.dispose()
    self.temp_dir.cleanup()

  def test_creates_one_audited_super_admin(self):
    with self.sessions() as db:
      user = create_initial_admin(
        db,
        username=" FirstAdmin ",
        email=" Admin@Example.test ",
        first_name="First",
        last_name="Admin",
        password="InitialSecure123!",
      )
      self.assertEqual(user.role, "super_admin")
      self.assertEqual(user.username, "firstadmin")
      self.assertTrue(verify_password("InitialSecure123!", user.password_hash))
      event = db.scalar(select(AuditEvent).where(AuditEvent.entity_id == user.id))
      self.assertEqual(event.action, "system.initial_admin_created")
      self.assertNotIn("password", str(event.after).lower())

  def test_refuses_to_bootstrap_when_any_user_exists(self):
    with self.sessions() as db:
      create_initial_admin(
        db, username="first", email="first@example.test", first_name="First", last_name="Admin", password="InitialSecure123!",
      )
      with self.assertRaisesRegex(ValueError, "only when the users table is empty"):
        create_initial_admin(
          db, username="second", email="second@example.test", first_name="Second", last_name="Admin", password="InitialSecure456!",
        )
      self.assertEqual(db.scalar(select(func.count(User.id))), 1)


if __name__ == "__main__":
  unittest.main()
