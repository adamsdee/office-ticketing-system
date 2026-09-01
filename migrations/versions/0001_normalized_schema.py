"""Create the normalized service desk schema."""

from alembic import op

from backend.database import Base
from backend import models  # noqa: F401


revision = "0001_normalized_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
  Base.metadata.create_all(bind=op.get_bind())


def downgrade():
  Base.metadata.drop_all(bind=op.get_bind())
