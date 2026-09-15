import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend.database import Base
from backend.models import User
from backend.security import verify_password
from scripts.seed_test_users import seed_test_users


class SeedTestUsersTests(unittest.TestCase):
  def setUp(self):
    self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(self.engine)

  def tearDown(self):
    self.engine.dispose()

  def test_creates_every_role_and_is_idempotent(self):
    with Session(self.engine) as db:
      created = seed_test_users(db, r"Buybetter\@1")
      self.assertEqual(created, ["super.admin", "admin.user", "team.lead", "standard.user"])
      users = list(db.scalars(select(User).order_by(User.username)))
      self.assertEqual({user.role for user in users}, {"super_admin", "admin", "team_lead", "user"})
      self.assertTrue(all(verify_password(r"Buybetter\@1", user.password_hash) for user in users))
      standard_user = next(user for user in users if user.username == "standard.user")
      team_lead = next(user for user in users if user.username == "team.lead")
      self.assertEqual(standard_user.lead_id, team_lead.id)
      self.assertEqual(seed_test_users(db, "different1"), [])
      db.refresh(standard_user)
      self.assertTrue(verify_password("different1", standard_user.password_hash))


if __name__ == "__main__":
  unittest.main()
