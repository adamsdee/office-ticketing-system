"""Replace In Progress with the Waiting-first ticket workflow."""

from datetime import UTC, datetime

from alembic import op
import sqlalchemy as sa


revision = "0008_waiting_ticket_workflow"
down_revision = "0007_default_lookup_values"
branch_labels = None
depends_on = None


def upgrade():
  connection = op.get_bind()
  now = datetime.now(UTC)
  connection.execute(sa.text("UPDATE tickets SET status = 'Waiting' WHERE status = 'In Progress'"))
  connection.execute(sa.text("UPDATE ticket_history SET action = replace(action, 'In Progress', 'Waiting') WHERE action LIKE '%In Progress%'"))
  waiting_id = connection.execute(sa.text("SELECT id FROM lookup_values WHERE kind = 'status' AND value = 'Waiting'")).scalar_one_or_none()
  in_progress_id = connection.execute(sa.text("SELECT id FROM lookup_values WHERE kind = 'status' AND value = 'In Progress'")).scalar_one_or_none()
  if waiting_id is None and in_progress_id is not None:
    connection.execute(
      sa.text("UPDATE lookup_values SET value = 'Waiting', active = :active, updated_at = :updated_at WHERE id = :id"),
      {"active": True, "updated_at": now, "id": in_progress_id},
    )
  elif waiting_id is None:
    connection.execute(
      sa.text(
        "INSERT INTO lookup_values (id, kind, value, active, sort_order, created_at, updated_at) "
        "VALUES ('LKP-DEFAULT-status-waiting', 'status', 'Waiting', :active, 0, :created_at, :updated_at)"
      ),
      {"active": True, "created_at": now, "updated_at": now},
    )
  if waiting_id is not None and in_progress_id is not None:
    connection.execute(sa.text("DELETE FROM lookup_values WHERE id = :id"), {"id": in_progress_id})
  ordering = ["Waiting", "Open", "Waiting for User", "Resolved", "Reopened", "Closed"]
  for position, value in enumerate(ordering):
    connection.execute(
      sa.text("UPDATE lookup_values SET active = :active, sort_order = :position, updated_at = :updated_at WHERE kind = 'status' AND value = :value"),
      {"active": True, "position": position, "updated_at": now, "value": value},
    )


def downgrade():
  connection = op.get_bind()
  now = datetime.now(UTC)
  connection.execute(sa.text("UPDATE tickets SET status = 'In Progress' WHERE status = 'Waiting'"))
  in_progress_id = connection.execute(sa.text("SELECT id FROM lookup_values WHERE kind = 'status' AND value = 'In Progress'")).scalar_one_or_none()
  waiting_id = connection.execute(sa.text("SELECT id FROM lookup_values WHERE kind = 'status' AND value = 'Waiting'")).scalar_one_or_none()
  if in_progress_id is None and waiting_id is not None:
    connection.execute(
      sa.text("UPDATE lookup_values SET value = 'In Progress', sort_order = 1, updated_at = :updated_at WHERE id = :id"),
      {"updated_at": now, "id": waiting_id},
    )
