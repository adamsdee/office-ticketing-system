"""Copy only user accounts from another BuyBetter PostgreSQL database."""

import os
from pathlib import Path

import sqlalchemy as sa

from backend.database import engine as destination_engine
from backend.models import User


def _postgres_url(value: str) -> str:
  if value.startswith("postgresql://"):
    return value.replace("postgresql://", "postgresql+psycopg://", 1)
  return value


def copy_users(source_url: str) -> int:
  source_engine = sa.create_engine(_postgres_url(source_url), pool_pre_ping=True)
  users = User.__table__

  try:
    with source_engine.connect() as source:
      source_rows = [dict(row) for row in source.execute(sa.select(users)).mappings()]

    with destination_engine.begin() as destination:
      existing = destination.scalar(sa.select(sa.func.count()).select_from(users)) or 0
      if existing:
        raise RuntimeError("Destination users table is not empty; no users were copied")

      if not source_rows:
        return 0

      lead_ids = {row["id"]: row.pop("lead_id", None) for row in source_rows}
      destination.execute(sa.insert(users), source_rows)
      for user_id, lead_id in lead_ids.items():
        if lead_id:
          destination.execute(sa.update(users).where(users.c.id == user_id).values(lead_id=lead_id))
    return len(source_rows)
  finally:
    source_engine.dispose()


def _source_url() -> str:
  direct = os.environ.get("BUYBETTER_SOURCE_DATABASE_URL", "").strip()
  if direct:
    return direct

  env_file = os.environ.get("BUYBETTER_SOURCE_ENV_FILE", "").strip()
  if env_file:
    for line in Path(env_file).read_text(encoding="utf-8").splitlines():
      key, separator, value = line.partition("=")
      if separator and key.strip() == "BUYBETTER_DATABASE_URL":
        return value.strip().strip("'\"")
  return ""


def main() -> None:
  source_url = _source_url()
  if not source_url:
    raise SystemExit("A source database URL is required")
  count = copy_users(source_url)
  print(f"Copied {count} user account(s); no other records were transferred")


if __name__ == "__main__":
  main()
