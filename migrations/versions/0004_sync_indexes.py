"""Add indexes used by incremental synchronization."""

from alembic import op
import sqlalchemy as sa


revision = "0004_sync_indexes"
down_revision = "0003_ticket_attachments"
branch_labels = None
depends_on = None


INDEXES = [
  ("users", "ix_users_lead_updated", ["lead_id", "updated_at"]),
  ("tickets", "ix_tickets_requester_updated", ["requester_id", "updated_at"]),
  ("tickets", "ix_tickets_assignee_updated", ["assigned_to_id", "updated_at"]),
  ("assets", "ix_assets_updated", ["updated_at"]),
  ("knowledge_articles", "ix_articles_published_updated", ["published", "updated_at"]),
  ("lookup_values", "ix_lookups_updated", ["updated_at"]),
  ("app_settings", "ix_app_settings_updated_at", ["updated_at"]),
]


def upgrade():
  inspector = sa.inspect(op.get_bind())
  for table, name, columns in INDEXES:
    existing = {item["name"] for item in inspector.get_indexes(table)}
    if name not in existing:
      op.create_index(name, table, columns)


def downgrade():
  inspector = sa.inspect(op.get_bind())
  for table, name, _columns in reversed(INDEXES):
    existing = {item["name"] for item in inspector.get_indexes(table)}
    if name in existing:
      op.drop_index(name, table_name=table)
