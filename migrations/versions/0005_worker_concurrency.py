"""Add scheduled-worker leases and email claims."""

from alembic import op
import sqlalchemy as sa


revision = "0005_worker_concurrency"
down_revision = "0004_sync_indexes"
branch_labels = None
depends_on = None


def upgrade():
  inspector = sa.inspect(op.get_bind())
  columns = {column["name"] for column in inspector.get_columns("email_outbox")}
  if "claimed_at" not in columns:
    op.add_column("email_outbox", sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True))
  if "claimed_by" not in columns:
    op.add_column("email_outbox", sa.Column("claimed_by", sa.String(length=120), nullable=True))
  indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("email_outbox")}
  if "ix_email_outbox_claimed_at" not in indexes:
    op.create_index("ix_email_outbox_claimed_at", "email_outbox", ["claimed_at"])
  if "ix_email_outbox_claimed_by" not in indexes:
    op.create_index("ix_email_outbox_claimed_by", "email_outbox", ["claimed_by"])
  if not sa.inspect(op.get_bind()).has_table("job_leases"):
    op.create_table(
      "job_leases",
      sa.Column("name", sa.String(length=120), nullable=False),
      sa.Column("owner", sa.String(length=120), nullable=False),
      sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
      sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
      sa.PrimaryKeyConstraint("name"),
    )
    op.create_index("ix_job_leases_expires_at", "job_leases", ["expires_at"])


def downgrade():
  if sa.inspect(op.get_bind()).has_table("job_leases"):
    op.drop_index("ix_job_leases_expires_at", table_name="job_leases")
    op.drop_table("job_leases")
  indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("email_outbox")}
  if "ix_email_outbox_claimed_by" in indexes:
    op.drop_index("ix_email_outbox_claimed_by", table_name="email_outbox")
  if "ix_email_outbox_claimed_at" in indexes:
    op.drop_index("ix_email_outbox_claimed_at", table_name="email_outbox")
  columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("email_outbox")}
  if "claimed_by" in columns:
    op.drop_column("email_outbox", "claimed_by")
  if "claimed_at" in columns:
    op.drop_column("email_outbox", "claimed_at")
