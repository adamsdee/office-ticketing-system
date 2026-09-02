"""Store default dropdown values as manageable database records."""

from datetime import UTC, datetime

from alembic import op
import sqlalchemy as sa


revision = "0007_default_lookup_values"
down_revision = "0006_user_deletion"
branch_labels = None
depends_on = None


DEFAULT_LOOKUPS = {
  "category": ["Hardware", "Software", "Network", "Access", "Facilities", "General"],
  "priority": ["Critical", "High", "Medium", "Low"],
  "impact": ["High", "Medium", "Low"],
  "urgency": ["High", "Medium", "Low"],
  "channel": ["Portal", "Email", "Phone", "Walk-in", "Teams"],
  "status": ["Open", "In Progress", "Waiting for User", "Resolved", "Reopened", "Closed"],
  "team": ["IT Support", "Infrastructure", "Applications", "Facilities", "HR Services", "Finance", "Operations"],
  "department": ["Executive Support", "IT", "Applications", "Finance", "Operations", "Facilities", "HR"],
}


def upgrade():
  connection = op.get_bind()
  now = datetime.now(UTC)
  for kind, values in DEFAULT_LOOKUPS.items():
    existing = {
      row[0].casefold()
      for row in connection.execute(sa.text("SELECT value FROM lookup_values WHERE kind = :kind"), {"kind": kind})
    }
    for position, value in enumerate(values):
      if value.casefold() in existing:
        continue
      connection.execute(
        sa.text(
          "INSERT INTO lookup_values (id, kind, value, active, sort_order, created_at, updated_at) "
          "VALUES (:id, :kind, :value, :active, :sort_order, :created_at, :updated_at)"
        ),
        {
          "id": f"LKP-DEFAULT-{kind}-{position}", "kind": kind, "value": value,
          "active": True, "sort_order": position, "created_at": now, "updated_at": now,
        },
      )


def downgrade():
  connection = op.get_bind()
  for kind, values in DEFAULT_LOOKUPS.items():
    for position, _value in enumerate(values):
      lookup_id = f"LKP-DEFAULT-{kind}-{position}"
      usage_checks = {
        "category": (("tickets", "category"),),
        "priority": (("tickets", "priority"),),
        "impact": (("tickets", "impact"),),
        "urgency": (("tickets", "urgency"),),
        "channel": (("tickets", "channel"),),
        "status": (("tickets", "status"),),
        "team": (("tickets", "team"), ("users", "team")),
        "department": (("users", "department"),),
      }
      value = connection.execute(
        sa.text("SELECT value FROM lookup_values WHERE id = :id"), {"id": lookup_id},
      ).scalar_one_or_none()
      if value is None:
        continue
      used = sum(
        connection.execute(
          sa.text(f"SELECT COUNT(*) FROM {table} WHERE {column} = :value"), {"value": value},
        ).scalar_one()
        for table, column in usage_checks[kind]
      )
      if not used:
        connection.execute(sa.text("DELETE FROM lookup_values WHERE id = :id"), {"id": lookup_id})
