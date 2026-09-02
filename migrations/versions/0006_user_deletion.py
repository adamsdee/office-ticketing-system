"""Allow historical records to survive permanent account deletion."""

from alembic import op
import sqlalchemy as sa


revision = "0006_user_deletion"
down_revision = "0005_worker_concurrency"
branch_labels = None
depends_on = None


def upgrade():
  for table, column in (
    ("tickets", "requester_id"),
    ("ticket_comments", "author_id"),
    ("ticket_attachments", "uploaded_by_id"),
  ):
    with op.batch_alter_table(table) as batch_op:
      batch_op.alter_column(column, existing_type=sa.String(length=64), nullable=True)


def downgrade():
  connection = op.get_bind()
  for table, column in (
    ("tickets", "requester_id"),
    ("ticket_comments", "author_id"),
    ("ticket_attachments", "uploaded_by_id"),
  ):
    missing = connection.execute(sa.text(f"SELECT COUNT(*) FROM {table} WHERE {column} IS NULL")).scalar_one()
    if missing:
      raise RuntimeError(f"Cannot downgrade: {table}.{column} contains deleted-user references")
    with op.batch_alter_table(table) as batch_op:
      batch_op.alter_column(column, existing_type=sa.String(length=64), nullable=False)
