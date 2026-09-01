"""Add durable application rate-limit events."""

from alembic import op
import sqlalchemy as sa


revision = "0002_rate_limit_events"
down_revision = "0001_normalized_schema"
branch_labels = None
depends_on = None


def upgrade():
  connection = op.get_bind()
  if sa.inspect(connection).has_table("rate_limit_events"):
    return
  op.create_table(
    "rate_limit_events",
    sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
    sa.Column("action", sa.String(length=80), nullable=False),
    sa.Column("identity", sa.String(length=320), nullable=False),
    sa.Column("ip_address", sa.String(length=64), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint("id"),
  )
  op.create_index("ix_rate_limit_action_identity_created", "rate_limit_events", ["action", "identity", "created_at"])
  op.create_index("ix_rate_limit_action_ip_created", "rate_limit_events", ["action", "ip_address", "created_at"])


def downgrade():
  op.drop_index("ix_rate_limit_action_ip_created", table_name="rate_limit_events")
  op.drop_index("ix_rate_limit_action_identity_created", table_name="rate_limit_events")
  op.drop_table("rate_limit_events")
