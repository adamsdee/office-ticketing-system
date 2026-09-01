"""Add private ticket attachment metadata."""

from alembic import op
import sqlalchemy as sa


revision = "0003_ticket_attachments"
down_revision = "0002_rate_limit_events"
branch_labels = None
depends_on = None


def upgrade():
  connection = op.get_bind()
  if sa.inspect(connection).has_table("ticket_attachments"):
    return
  op.create_table(
    "ticket_attachments",
    sa.Column("id", sa.String(length=64), nullable=False),
    sa.Column("ticket_id", sa.String(length=64), nullable=False),
    sa.Column("uploaded_by_id", sa.String(length=64), nullable=False),
    sa.Column("original_name", sa.String(length=240), nullable=False),
    sa.Column("stored_name", sa.String(length=120), nullable=False),
    sa.Column("content_type", sa.String(length=120), nullable=False),
    sa.Column("size_bytes", sa.Integer(), nullable=False),
    sa.Column("sha256", sa.String(length=64), nullable=False),
    sa.Column("scan_status", sa.String(length=40), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="CASCADE"),
    sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], ondelete="RESTRICT"),
    sa.PrimaryKeyConstraint("id"),
    sa.UniqueConstraint("stored_name"),
  )
  op.create_index(op.f("ix_ticket_attachments_ticket_id"), "ticket_attachments", ["ticket_id"])
  op.create_index(op.f("ix_ticket_attachments_sha256"), "ticket_attachments", ["sha256"])
  op.create_index(op.f("ix_ticket_attachments_created_at"), "ticket_attachments", ["created_at"])


def downgrade():
  op.drop_index(op.f("ix_ticket_attachments_created_at"), table_name="ticket_attachments")
  op.drop_index(op.f("ix_ticket_attachments_sha256"), table_name="ticket_attachments")
  op.drop_index(op.f("ix_ticket_attachments_ticket_id"), table_name="ticket_attachments")
  op.drop_table("ticket_attachments")
