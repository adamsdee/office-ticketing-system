"""add archive support for audit events

Revision ID: 0010_archive_audit_events
Revises: 0009_short_ticket_numbers
"""

from alembic import op
import sqlalchemy as sa


revision = "0010_archive_audit_events"
down_revision = "0009_short_ticket_numbers"
branch_labels = None
depends_on = None


def upgrade() -> None:
  inspector = sa.inspect(op.get_bind())
  columns = {column["name"] for column in inspector.get_columns("audit_events")}
  if "archived_at" not in columns:
    op.add_column("audit_events", sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
  indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("audit_events")}
  if "ix_audit_events_archived_at" not in indexes:
    op.create_index("ix_audit_events_archived_at", "audit_events", ["archived_at"], unique=False)


def downgrade() -> None:
  op.drop_index("ix_audit_events_archived_at", table_name="audit_events")
  op.drop_column("audit_events", "archived_at")
