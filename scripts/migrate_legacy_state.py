"""Import the legacy app_state JSON document into the normalized database.

The source database is read-only. The command refuses to run when normalized
users already exist, making the migration safe to retry after a failed empty run.
"""

import argparse
import json
import sqlite3
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.database import Base, SessionLocal, engine  # noqa: E402
from backend.models import (  # noqa: E402
  AppSetting,
  Asset,
  AssetHistory,
  AuditEvent,
  KnowledgeArticle,
  LookupValue,
  Ticket,
  TicketComment,
  TicketHistory,
  User,
  new_id,
  utcnow,
)
from backend.security import password_hasher  # noqa: E402


def parse_datetime(value, fallback=None):
  if not value:
    return fallback
  text = str(value).strip().replace("Z", "+00:00")
  try:
    parsed = datetime.fromisoformat(text.replace(" ", "T"))
  except ValueError:
    return fallback
  return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def parse_date(value):
  if not value:
    return None
  try:
    return date.fromisoformat(str(value)[:10])
  except ValueError:
    return None


def read_legacy_state(path: Path) -> dict:
  if not path.is_file():
    raise RuntimeError(f"Legacy database not found: {path}")
  uri = f"file:{path.as_posix()}?mode=ro"
  with sqlite3.connect(uri, uri=True) as connection:
    row = connection.execute("SELECT state_json FROM app_state WHERE id=1").fetchone()
  if not row or not row[0]:
    raise RuntimeError("Legacy database does not contain app state")
  state = json.loads(row[0])
  if not isinstance(state, dict) or not state.get("people"):
    raise RuntimeError("Legacy state is invalid or empty")
  return state


def migrate(state: dict) -> dict[str, int]:
  Base.metadata.create_all(engine)
  counts = {"users": 0, "tickets": 0, "assets": 0, "articles": 0, "lookups": 0, "audit": 0}
  with SessionLocal.begin() as db:
    if db.scalar(select(func.count(User.id))):
      raise RuntimeError("Normalized database already contains users; migration was not run")

    for person in state.get("people", []):
      raw_password = str(person.get("password") or new_id("temporary-password"))
      db.add(User(
        id=person["id"], username=person["username"].strip().lower(),
        password_hash=password_hasher.hash(raw_password), first_name=person.get("firstName", "").strip() or "Unknown",
        last_name=person.get("lastName", "").strip() or "User", email=person.get("email", "").strip().lower(),
        role=person.get("role", "user"), department=person.get("department", ""), team=person.get("team", ""),
        lead_id=None, active=bool(person.get("active", True)), archived=bool(person.get("archived", False)),
        must_change_password=True,
      ))
      counts["users"] += 1
    db.flush()
    for person in state.get("people", []):
      if person.get("leadId"):
        db.get(User, person["id"]).lead_id = person["leadId"]

    for ticket_data in state.get("tickets", []):
      created_at = parse_datetime(ticket_data.get("createdAt"), utcnow())
      ticket = Ticket(
        id=ticket_data["id"], title=ticket_data.get("title", "Untitled"), description=ticket_data.get("description", ""),
        requester_id=ticket_data["requesterId"], assigned_to_id=ticket_data.get("assignedToId"),
        category=ticket_data.get("category", "General"), priority=ticket_data.get("priority", "Medium"),
        impact=ticket_data.get("impact", "Medium"), urgency=ticket_data.get("urgency", "Medium"),
        channel=ticket_data.get("channel", "Portal"), team=ticket_data.get("team", "IT Support"),
        status=ticket_data.get("status", "Open"), created_at=created_at, updated_at=created_at,
        due_at=created_at + timedelta(hours=24), treated_at=parse_datetime(ticket_data.get("treatedAt")),
        resolved_at=parse_datetime(ticket_data.get("resolvedAt")), closed_at=parse_datetime(ticket_data.get("closedAt")),
        timer_paused_at=parse_datetime(ticket_data.get("timerPausedAt")), paused_seconds=int(ticket_data.get("pausedMilliseconds", 0) / 1000),
      )
      db.add(ticket)
      counts["tickets"] += 1
      for comment in ticket_data.get("comments", []):
        db.add(TicketComment(
          ticket_id=ticket.id, author_id=comment.get("authorId") or ticket.requester_id,
          body=comment.get("body", ""), internal=bool(comment.get("internal", False)),
          created_at=parse_datetime(comment.get("at"), created_at),
        ))
      for history in ticket_data.get("history", []):
        db.add(TicketHistory(
          ticket_id=ticket.id, actor_id=history.get("actorId"), action=history.get("action", "Imported history"),
          details={"source": "legacy"}, created_at=parse_datetime(history.get("at"), created_at),
        ))

    people_by_name = {
      f"{person.get('firstName', '')} {person.get('lastName', '')}".strip().lower(): person["id"]
      for person in state.get("people", [])
    }
    for asset_data in state.get("assets", []):
      current_name = asset_data.get("currentUser", "").strip()
      asset = Asset(
        id=asset_data["id"], device=asset_data.get("device", "Unknown"),
        brand_model=asset_data.get("brandModel", "Unknown"), serial_number=asset_data.get("serialNumber", asset_data["id"]),
        operating_system=asset_data.get("os", ""), status=asset_data.get("status", "unassigned"),
        condition=asset_data.get("condition", "good"), remark=asset_data.get("remark", ""),
        assigned_user_id=people_by_name.get(current_name.lower()), assigned_to_text=current_name,
        assigned_date=parse_date(asset_data.get("assignedDate")), returned_date=parse_date(asset_data.get("returnedDate")),
        archived_at=utcnow() if asset_data.get("archived") else None,
      )
      db.add(asset)
      counts["assets"] += 1
      for history in asset_data.get("history", []):
        db.add(AssetHistory(
          asset_id=asset.id, assigned_user_id=people_by_name.get(str(history.get("user", "")).lower()),
          action=history.get("action", "Imported history"), details={"source": "legacy", "user": history.get("user", "")},
          created_at=parse_datetime(history.get("at"), utcnow()),
        ))

    for article_data in state.get("articles", []):
      db.add(KnowledgeArticle(
        title=article_data.get("title", "Untitled"), category=article_data.get("category", "General"),
        visibility=article_data.get("visibility", "All employees"), content=article_data.get("content", ""), published=True,
      ))
      counts["articles"] += 1

    for kind, values in state.get("lookups", {}).items():
      for position, value in enumerate(values):
        db.add(LookupValue(kind=kind, value=str(value), sort_order=position))
        counts["lookups"] += 1

    for key in ("notificationSettings", "timeSettings", "assetCounterConfig"):
      value = state.get(key)
      if value is not None:
        db.add(AppSetting(key=key, value=value if isinstance(value, dict) else {"values": value}))

    for log in state.get("activityLogs", []):
      db.add(AuditEvent(
        id=log.get("id") or new_id("AUD"), actor_id=log.get("actorId"), action=log.get("action", "legacy.activity"),
        entity_type="legacy_activity", entity_id=None, before=None, after={"details": log.get("details", "")},
        request_id="legacy-migration", created_at=parse_datetime(log.get("at"), utcnow()),
      ))
      counts["audit"] += 1
    db.add(AuditEvent(
      action="system.legacy_migrated", entity_type="system", entity_id="app_state", before=None,
      after=counts.copy(), request_id="legacy-migration",
    ))
  return counts


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("--source", type=Path, default=ROOT / "data" / "buybetter_service_desk.db")
  args = parser.parse_args()
  counts = migrate(read_legacy_state(args.source.resolve()))
  print(json.dumps({"ok": True, "migrated": counts}, indent=2))


if __name__ == "__main__":
  main()
