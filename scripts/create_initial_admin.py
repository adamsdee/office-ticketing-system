"""Create the first super administrator in a newly migrated database."""

import argparse
import os

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import AuditEvent, User
from backend.security import hash_password


def create_initial_admin(
  db: Session,
  *,
  username: str,
  email: str,
  first_name: str,
  last_name: str,
  password: str,
) -> User:
  if (db.scalar(select(func.count(User.id))) or 0) != 0:
    raise ValueError("Bootstrap is permitted only when the users table is empty")
  username = username.strip().lower()
  email = email.strip().lower()
  if not username or len(username) > 80:
    raise ValueError("Username must contain 1 to 80 characters")
  if "@" not in email or len(email) > 320:
    raise ValueError("A valid email address is required")
  if not first_name.strip() or not last_name.strip():
    raise ValueError("First and last name are required")
  user = User(
    username=username,
    email=email,
    first_name=first_name.strip(),
    last_name=last_name.strip(),
    password_hash=hash_password(password),
    role="super_admin",
    department="IT",
    team="IT Support",
  )
  db.add(user)
  db.flush()
  db.add(AuditEvent(
    actor_id=user.id,
    action="system.initial_admin_created",
    entity_type="user",
    entity_id=user.id,
    before=None,
    after={"username": user.username, "email": user.email, "role": user.role},
    request_id="cli-bootstrap",
    ip_address=None,
    user_agent="scripts.create_initial_admin",
  ))
  db.commit()
  return user


def main() -> None:
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--username", required=True)
  parser.add_argument("--email", required=True)
  parser.add_argument("--first-name", required=True)
  parser.add_argument("--last-name", required=True)
  args = parser.parse_args()
  password = os.environ.get("BUYBETTER_INITIAL_ADMIN_PASSWORD")
  if not password:
    raise SystemExit("Set BUYBETTER_INITIAL_ADMIN_PASSWORD in the process environment")
  try:
    with SessionLocal() as db:
      user = create_initial_admin(
        db,
        username=args.username,
        email=args.email,
        first_name=args.first_name,
        last_name=args.last_name,
        password=password,
      )
  except ValueError as exc:
    raise SystemExit(str(exc)) from exc
  print(f"Created initial super administrator: {user.username} ({user.id})")


if __name__ == "__main__":
  main()
