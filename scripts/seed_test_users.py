"""Create the four temporary role-validation accounts for a test deployment."""

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import AuditEvent, User
from backend.security import hash_password, validate_password, verify_password


TEST_USERS = (
  {
    "username": "super.admin",
    "email": "super.admin@buybetter.test",
    "first_name": "Super",
    "last_name": "Admin",
    "role": "super_admin",
  },
  {
    "username": "admin.user",
    "email": "admin.user@buybetter.test",
    "first_name": "Admin",
    "last_name": "User",
    "role": "admin",
  },
  {
    "username": "team.lead",
    "email": "team.lead@buybetter.test",
    "first_name": "Team",
    "last_name": "Lead",
    "role": "team_lead",
  },
  {
    "username": "standard.user",
    "email": "standard.user@buybetter.test",
    "first_name": "Standard",
    "last_name": "User",
    "role": "user",
  },
)


def seed_test_users(db: Session, password: str) -> list[str]:
  # Validate once up front. Existing test accounts are updated only when the
  # explicitly supplied deployment password differs from their stored hash.
  validate_password(password)
  created: list[str] = []
  team_lead: User | None = None

  for details in TEST_USERS:
    user = db.scalar(select(User).where(User.username == details["username"]))
    if user is None:
      user = User(
        **details,
        password_hash=hash_password(password),
        department="IT",
        team="IT Support",
        active=True,
        archived=False,
        must_change_password=False,
      )
      db.add(user)
      db.flush()
      db.add(AuditEvent(
        actor_id=None,
        action="system.test_user_created",
        entity_type="user",
        entity_id=user.id,
        before=None,
        after={"username": user.username, "role": user.role},
        request_id="test-user-bootstrap",
        ip_address=None,
        user_agent="scripts.seed_test_users",
      ))
      created.append(user.username)
    elif not verify_password(password, user.password_hash):
      user.password_hash = hash_password(password)
      user.must_change_password = False
      db.add(AuditEvent(
        actor_id=None,
        action="system.test_user_password_synchronized",
        entity_type="user",
        entity_id=user.id,
        before=None,
        after={"username": user.username},
        request_id="test-user-bootstrap",
        ip_address=None,
        user_agent="scripts.seed_test_users",
      ))
    if details["role"] == "team_lead":
      team_lead = user

  standard_user = db.scalar(select(User).where(User.username == "standard.user"))
  if standard_user and team_lead and standard_user.lead_id is None:
    standard_user.lead_id = team_lead.id

  db.commit()
  return created


def main() -> None:
  password = os.environ.get("BUYBETTER_TEST_USERS_PASSWORD")
  if not password:
    raise SystemExit("Set BUYBETTER_TEST_USERS_PASSWORD in the process environment")
  with SessionLocal() as db:
    created = seed_test_users(db, password)
  if created:
    print("Created temporary test users: " + ", ".join(created))
  else:
    print("Temporary test users ready: super.admin, admin.user, team.lead, standard.user")


if __name__ == "__main__":
  main()
