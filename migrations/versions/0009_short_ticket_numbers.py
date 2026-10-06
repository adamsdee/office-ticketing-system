"""add stable short ticket display numbers

Revision ID: 0009_short_ticket_numbers
Revises: 0008_waiting_ticket_workflow
"""

from alembic import op
import sqlalchemy as sa


revision = "0009_short_ticket_numbers"
down_revision = "0008_waiting_ticket_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
  op.add_column("tickets", sa.Column("display_number", sa.Integer(), nullable=True))
  connection = op.get_bind()
  ticket_ids = connection.execute(sa.text("SELECT id FROM tickets ORDER BY created_at, id")).scalars().all()
  for number, ticket_id in enumerate(ticket_ids, start=1):
    connection.execute(sa.text("UPDATE tickets SET display_number = :number WHERE id = :ticket_id"), {"number": number, "ticket_id": ticket_id})
  op.create_index("ix_tickets_display_number", "tickets", ["display_number"], unique=True)


def downgrade() -> None:
  op.drop_index("ix_tickets_display_number", table_name="tickets")
  op.drop_column("tickets", "display_number")
